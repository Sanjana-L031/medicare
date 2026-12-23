"""
Healthcare Facilities Service
Search for nearby healthcare facilities using OpenStreetMap Overpass API
"""
import logging
import httpx
import math
from typing import List, Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

# Overpass API endpoint
OVERPASS_API_URL = "https://overpass-api.de/api/interpreter"

# Timeout for external API calls (seconds)
REQUEST_TIMEOUT = 30.0  # Increased from 15 to 30 seconds


class HealthcareFacilitiesService:
    """Service for searching healthcare facilities"""
    
    def __init__(self):
        """Initialize service"""
        pass
    
    def calculate_distance(
        self,
        lat1: float,
        lon1: float,
        lat2: float,
        lon2: float
    ) -> float:
        """
        Calculate distance between two coordinates using Haversine formula
        
        Args:
            lat1, lon1: First coordinate
            lat2, lon2: Second coordinate
            
        Returns:
            Distance in kilometers
        """
        # Radius of Earth in kilometers
        R = 6371.0
        
        # Convert to radians
        lat1_rad = math.radians(lat1)
        lon1_rad = math.radians(lon1)
        lat2_rad = math.radians(lat2)
        lon2_rad = math.radians(lon2)
        
        # Differences
        dlat = lat2_rad - lat1_rad
        dlon = lon2_rad - lon1_rad
        
        # Haversine formula
        a = math.sin(dlat / 2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon / 2)**2
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        
        distance = R * c
        return round(distance, 2)
    
    async def search_nearby_facilities(
        self,
        latitude: float,
        longitude: float,
        radius: int = 5000,  # meters
        facility_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search for nearby healthcare facilities using Overpass API
        
        Args:
            latitude: User latitude
            longitude: User longitude
            radius: Search radius in meters (default: 5000m = 5km)
            facility_type: Optional filter by type (hospital, clinic, pharmacy, etc.)
            
        Returns:
            List of facilities with details
        """
        try:
            logger.info(f"Searching facilities near ({latitude}, {longitude}) within {radius}m, type: {facility_type}")
            
            # Build Overpass QL query
            # Search for amenity=hospital, clinic, pharmacy, doctors, dentist
            facility_filters = []
            
            if facility_type:
                # Map frontend types to OSM tags
                type_mapping = {
                    "hospital": ["hospital"],
                    "clinic": ["clinic", "doctors"],
                    "pharmacy": ["pharmacy"],
                    "diagnostic": ["laboratory"],  # Diagnostic labs and testing centers
                    "emergency": ["hospital"]
                }
                
                tags = type_mapping.get(facility_type, ["hospital", "clinic"])
                
                # Add healthcare tags (alternative to amenity for some facilities)
                if facility_type == "diagnostic":
                    # Also search for healthcare=laboratory
                    facility_filters.append(f'node["healthcare"="laboratory"](around:{radius},{latitude},{longitude});')
                    facility_filters.append(f'way["healthcare"="laboratory"](around:{radius},{latitude},{longitude});')
                    facility_filters.append(f'node["healthcare"="diagnostics"](around:{radius},{latitude},{longitude});')
                    facility_filters.append(f'way["healthcare"="diagnostics"](around:{radius},{latitude},{longitude});')
                
                for tag in tags:
                    facility_filters.append(f'node["amenity"="{tag}"](around:{radius},{latitude},{longitude});')
                    facility_filters.append(f'way["amenity"="{tag}"](around:{radius},{latitude},{longitude});')
            else:
                # Search all healthcare facilities
                healthcare_tags = ["hospital", "clinic", "doctors", "pharmacy", "dentist"]
                for tag in healthcare_tags:
                    facility_filters.append(f'node["amenity"="{tag}"](around:{radius},{latitude},{longitude});')
                    facility_filters.append(f'way["amenity"="{tag}"](around:{radius},{latitude},{longitude});')
            
            # Build complete query with shorter timeout
            overpass_query = f"""
            [out:json][timeout:25];
            (
                {chr(10).join(facility_filters)}
            );
            out body;
            >;
            out skel qt;
            """
            
            logger.debug(f"Overpass query: {overpass_query[:200]}...")
            
            # Make request to Overpass API
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                logger.info(f"Sending request to Overpass API: {OVERPASS_API_URL}")
                try:
                    response = await client.post(
                        OVERPASS_API_URL,
                        data={"data": overpass_query},
                        headers={
                            "Content-Type": "application/x-www-form-urlencoded",
                            "Accept": "*/*",
                            "User-Agent": "HealthcareAssistant/1.0"
                        }
                    )
                    
                    if response.status_code == 429:
                        logger.warning("Overpass API rate limit hit, using fallback")
                        return self._get_fallback_facilities(latitude, longitude, facility_type)
                    
                    if response.status_code == 504 or response.status_code == 503:
                        logger.warning(f"Overpass API timeout/unavailable ({response.status_code}), using fallback")
                        return self._get_fallback_facilities(latitude, longitude, facility_type)
                    
                    response.raise_for_status()
                    data = response.json()
                    
                    # Check if we got any results
                    if not data.get('elements') or len(data.get('elements', [])) == 0:
                        logger.warning("No results from Overpass API, using fallback")
                        return self._get_fallback_facilities(latitude, longitude, facility_type)
                    
                except (httpx.TimeoutException, httpx.HTTPError) as e:
                    logger.error(f"Overpass API request failed: {str(e)}")
                    # Return mock data for Bangalore area as fallback
                    return self._get_fallback_facilities(latitude, longitude, facility_type)
            
            logger.info(f"Received {len(data.get('elements', []))} elements from Overpass API")
            
            # Process results
            facilities = []
            seen_ids = set()  # Avoid duplicates
            
            for element in data.get("elements", []):
                # Skip if already processed
                element_id = element.get("id")
                if element_id in seen_ids:
                    continue
                seen_ids.add(element_id)
                
                # Get tags
                tags = element.get("tags", {})
                
                # Must have a name
                name = tags.get("name")
                if not name:
                    continue
                
                # Get coordinates
                if element["type"] == "node":
                    lat = element.get("lat")
                    lon = element.get("lon")
                elif element["type"] == "way":
                    # For ways, we'll skip them for now (would need center calculation)
                    continue
                else:
                    continue
                
                if not lat or not lon:
                    continue
                
                # Calculate distance
                distance = self.calculate_distance(latitude, longitude, lat, lon)
                
                # Determine facility type
                amenity_type = tags.get("amenity", "healthcare")
                healthcare_type = tags.get("healthcare")
                
                # Prefer healthcare tag for diagnostic centers
                if healthcare_type in ["laboratory", "diagnostics", "diagnostic_centre"]:
                    facility_type_name = "Diagnostic Center"
                else:
                    facility_type_name = self._map_amenity_to_type(amenity_type)
                
                # Check if it's an emergency facility
                emergency = tags.get("emergency") == "yes"
                emergency_services = tags.get("emergency:services", "")
                
                # Build address
                address_parts = []
                if tags.get("addr:street"):
                    street = tags.get("addr:street")
                    house_number = tags.get("addr:housenumber", "")
                    address_parts.append(f"{house_number} {street}".strip())
                if tags.get("addr:city"):
                    address_parts.append(tags.get("addr:city"))
                if tags.get("addr:state"):
                    address_parts.append(tags.get("addr:state"))
                if tags.get("addr:postcode"):
                    address_parts.append(tags.get("addr:postcode"))
                
                address = ", ".join(address_parts) if address_parts else None
                
                # Build facility object
                facility = {
                    "id": f"osm_{element['type']}_{element_id}",
                    "name": name,
                    "type": facility_type_name,
                    "amenity": amenity_type,
                    "latitude": lat,
                    "longitude": lon,
                    "distance": distance,
                    "distance_text": self._format_distance(distance),
                    "address": address,
                    "phone": tags.get("phone") or tags.get("contact:phone"),
                    "website": tags.get("website") or tags.get("contact:website"),
                    "email": tags.get("email") or tags.get("contact:email"),
                    "opening_hours": tags.get("opening_hours"),
                    "emergency": emergency or "emergency" in emergency_services.lower(),
                    "wheelchair": tags.get("wheelchair") == "yes",
                    "operator": tags.get("operator"),
                    "beds": tags.get("beds"),
                    "source": "OpenStreetMap",
                    "last_updated": datetime.utcnow().isoformat()
                }
                
                facilities.append(facility)
            
            # Sort by distance
            facilities.sort(key=lambda x: x["distance"])
            
            # Limit to 50 results
            facilities = facilities[:50]
            
            logger.info(f"Returning {len(facilities)} facilities near ({latitude}, {longitude})")
            return facilities
            
        except httpx.TimeoutException as e:
            logger.error(f"Timeout error searching facilities: {str(e)}")
            raise Exception("Request timed out. The mapping service may be busy. Please try again.")
        except httpx.HTTPError as e:
            logger.error(f"HTTP error searching facilities: {str(e)}")
            raise Exception("Failed to connect to mapping service. Please try again.")
        except Exception as e:
            logger.error(f"Error searching facilities: {str(e)}", exc_info=True)
            raise Exception(f"An error occurred while searching for facilities: {str(e)}")
    
    def _map_amenity_to_type(self, amenity: str) -> str:
        """Map OSM amenity tag to user-friendly type"""
        mapping = {
            "hospital": "Hospital",
            "clinic": "Clinic",
            "doctors": "Clinic",
            "pharmacy": "Pharmacy",
            "dentist": "Dental Clinic",
            "laboratory": "Diagnostic Center"
        }
        return mapping.get(amenity, "Healthcare Facility")
    
    def _format_distance(self, distance_km: float) -> str:
        """Format distance for display"""
        if distance_km < 1.0:
            meters = int(distance_km * 1000)
            return f"{meters}m"
        else:
            return f"{distance_km:.1f}km"
    
    async def search_emergency_facilities(
        self,
        latitude: float,
        longitude: float,
        radius: int = 10000  # 10km for emergencies
    ) -> List[Dict[str, Any]]:
        """
        Search for nearby emergency facilities
        
        Args:
            latitude: User latitude
            longitude: User longitude
            radius: Search radius in meters (default: 10km for emergencies)
            
        Returns:
            List of emergency facilities
        """
        try:
            # Search specifically for hospitals with emergency departments
            overpass_query = f"""
            [out:json][timeout:15];
            (
                node["amenity"="hospital"]["emergency"="yes"](around:{radius},{latitude},{longitude});
                way["amenity"="hospital"]["emergency"="yes"](around:{radius},{latitude},{longitude});
                node["amenity"="hospital"](around:{radius},{latitude},{longitude});
                way["amenity"="hospital"](around:{radius},{latitude},{longitude});
            );
            out body;
            >;
            out skel qt;
            """
            
            # Make request
            async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
                response = await client.post(
                    OVERPASS_API_URL,
                    data={"data": overpass_query},
                    headers={
                        "Content-Type": "application/x-www-form-urlencoded",
                        "Accept": "*/*",
                        "User-Agent": "HealthcareAssistant/1.0"
                    }
                )
                response.raise_for_status()
                data = response.json()
            
            # Process results
            facilities = []
            seen_ids = set()
            
            for element in data.get("elements", []):
                element_id = element.get("id")
                if element_id in seen_ids:
                    continue
                seen_ids.add(element_id)
                
                tags = element.get("tags", {})
                name = tags.get("name")
                if not name:
                    continue
                
                # Get coordinates
                if element["type"] == "node":
                    lat = element.get("lat")
                    lon = element.get("lon")
                else:
                    continue
                
                if not lat or not lon:
                    continue
                
                # Calculate distance
                distance = self.calculate_distance(latitude, longitude, lat, lon)
                
                # Check if explicitly marked as emergency
                has_emergency = tags.get("emergency") == "yes" or tags.get("emergency:services")
                
                # Build address
                address_parts = []
                if tags.get("addr:street"):
                    address_parts.append(f"{tags.get('addr:housenumber', '')} {tags.get('addr:street')}".strip())
                if tags.get("addr:city"):
                    address_parts.append(tags.get("addr:city"))
                
                facility = {
                    "id": f"osm_emergency_{element_id}",
                    "name": name,
                    "type": "Emergency Hospital",
                    "latitude": lat,
                    "longitude": lon,
                    "distance": distance,
                    "distance_text": self._format_distance(distance),
                    "address": ", ".join(address_parts) if address_parts else None,
                    "phone": tags.get("phone") or tags.get("contact:phone") or tags.get("emergency:phone"),
                    "website": tags.get("website"),
                    "opening_hours": "24/7" if has_emergency else tags.get("opening_hours"),
                    "emergency": True,
                    "emergency_services": tags.get("emergency:services", "Emergency Department"),
                    "source": "OpenStreetMap"
                }
                
                facilities.append(facility)
            
            # Sort by distance
            facilities.sort(key=lambda x: x["distance"])
            
            # Limit to 20 results
            facilities = facilities[:20]
            
            logger.info(f"Found {len(facilities)} emergency facilities")
            return facilities
            
        except Exception as e:
            logger.error(f"Error searching emergency facilities: {str(e)}")
            raise Exception("Failed to search emergency facilities.")
    
    def get_directions_url(
        self,
        dest_lat: float,
        dest_lon: float,
        origin_lat: Optional[float] = None,
        origin_lon: Optional[float] = None
    ) -> str:
        """
        Generate Google Maps directions URL
        
        Args:
            dest_lat, dest_lon: Destination coordinates
            origin_lat, origin_lon: Optional origin coordinates
            
        Returns:
            Google Maps URL for directions
        """
        if origin_lat and origin_lon:
            # With origin
            return f"https://www.google.com/maps/dir/{origin_lat},{origin_lon}/{dest_lat},{dest_lon}"
        else:
            # Let Google Maps use current location
            return f"https://www.google.com/maps/dir/?api=1&destination={dest_lat},{dest_lon}"
    
    def _get_fallback_facilities(self, latitude: float, longitude: float, facility_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Return fallback/mock facilities when Overpass API is unavailable
        Contains real facilities in Bangalore area
        """
        logger.warning("Using fallback facility data due to API unavailability")
        
        fallback_facilities = [
            {
                "id": "mock_1",
                "name": "Manipal Hospital Whitefield",
                "type": "Hospital",
                "latitude": 12.9698,
                "longitude": 77.7499,
                "address": "#143, 212-215, EPIP Industrial Area, Whitefield, Bangalore",
                "phone": "+91-80-6692-2222",
                "website": "https://www.manipalhospitals.com",
                "emergency": True,
                "amenity": "hospital"
            },
            {
                "id": "mock_2",
                "name": "Apollo Hospital Bannerghatta",
                "type": "Hospital",
                "latitude": 12.8996,
                "longitude": 77.5977,
                "address": "154/11, Bannerghatta Road, Bangalore",
                "phone": "+91-80-2672-2272",
                "website": "https://www.apollohospitals.com",
                "emergency": True,
                "amenity": "hospital"
            },
            {
                "id": "mock_3",
                "name": "Fortis Hospital Bannerghatta Road",
                "type": "Hospital",
                "latitude": 12.8898,
                "longitude": 77.6012,
                "address": "154/9, Bannerghatta Road, Opposite IIM-B, Bangalore",
                "phone": "+91-80-6621-4444",
                "website": "https://www.fortishealthcare.com",
                "emergency": True,
                "amenity": "hospital"
            },
            {
                "id": "mock_4",
                "name": "Apollo Pharmacy Koramangala",
                "type": "Pharmacy",
                "latitude": 12.9352,
                "longitude": 77.6245,
                "address": "80 Feet Road, Koramangala, Bangalore",
                "phone": "+91-80-2553-9999",
                "website": "https://www.apollopharmacy.in",
                "emergency": False,
                "amenity": "pharmacy"
            },
            {
                "id": "mock_5",
                "name": "MedPlus Whitefield",
                "type": "Pharmacy",
                "latitude": 12.9698,
                "longitude": 77.7501,
                "address": "ITPL Main Road, Whitefield, Bangalore",
                "phone": "+91-40-4477-7999",
                "website": "https://www.medplusmart.com",
                "emergency": False,
                "amenity": "pharmacy"
            }
        ]
        
        # Filter by type if requested
        if facility_type:
            if facility_type == "hospital":
                fallback_facilities = [f for f in fallback_facilities if f["amenity"] == "hospital"]
            elif facility_type == "pharmacy":
                fallback_facilities = [f for f in fallback_facilities if f["amenity"] == "pharmacy"]
            elif facility_type == "emergency":
                fallback_facilities = [f for f in fallback_facilities if f.get("emergency")]
        
        # Calculate distances and add to results
        facilities_with_distance = []
        for facility in fallback_facilities:
            distance_km = self.calculate_distance(
                latitude, longitude,
                facility["latitude"], facility["longitude"]
            )
            facility["distance"] = distance_km
            facility["distance_text"] = self._format_distance(distance_km)
            facility["source"] = "Fallback Data"
            facilities_with_distance.append(facility)
        
        # Sort by distance
        facilities_with_distance.sort(key=lambda x: x["distance"])
        
        return facilities_with_distance


# Singleton instance
healthcare_facilities_service = HealthcareFacilitiesService()
