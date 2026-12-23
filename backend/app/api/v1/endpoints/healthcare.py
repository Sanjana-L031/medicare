"""
Healthcare Facilities API Endpoints
Search for nearby hospitals, clinics, pharmacies, and diagnostic centers
"""
import logging
from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from app.services.healthcare_facilities_service import healthcare_facilities_service

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/test")
async def test_overpass_connection():
    """
    Test endpoint to verify Overpass API connectivity
    """
    import httpx
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Simple test query for a hospital in Bangalore
            test_query = """
            [out:json][timeout:5];
            node["amenity"="hospital"](around:1000,12.9716,77.5946);
            out body 1;
            """
            response = await client.post(
                "https://overpass-api.de/api/interpreter",
                data={"data": test_query},
                headers={
                    "Content-Type": "application/x-www-form-urlencoded",
                    "Accept": "*/*"
                }
            )
            return {
                "status": "success",
                "status_code": response.status_code,
                "response_length": len(response.text),
                "sample": response.text[:500]
            }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "error_type": type(e).__name__
        }


@router.get("/nearby")
async def get_nearby_facilities(
    latitude: float = Query(..., ge=-90, le=90, description="User latitude"),
    longitude: float = Query(..., ge=-180, le=180, description="User longitude"),
    radius: int = Query(5000, ge=100, le=50000, description="Search radius in meters (100m - 50km)"),
    facility_type: Optional[str] = Query(None, description="Filter by type: hospital, clinic, pharmacy, diagnostic, emergency")
):
    """
    Get nearby healthcare facilities
    
    - **latitude**: User's latitude (-90 to 90)
    - **longitude**: User's longitude (-180 to 180)
    - **radius**: Search radius in meters (default: 5000m = 5km, max: 50km)
    - **facility_type**: Optional filter (hospital, clinic, pharmacy, diagnostic, emergency)
    
    Returns list of facilities with:
    - Name, type, coordinates
    - Distance from user
    - Address, phone, website
    - Opening hours (if available)
    - Emergency status
    
    **Data Source**: OpenStreetMap (real facility data)
    """
    try:
        facilities = await healthcare_facilities_service.search_nearby_facilities(
            latitude=latitude,
            longitude=longitude,
            radius=radius,
            facility_type=facility_type
        )
        
        return {
            "success": True,
            "count": len(facilities),
            "facilities": facilities,
            "search_location": {
                "latitude": latitude,
                "longitude": longitude,
                "radius": radius
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting nearby facilities: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve nearby facilities. Please try again."
        )


@router.get("/emergency")
async def get_emergency_facilities(
    latitude: float = Query(..., ge=-90, le=90, description="User latitude"),
    longitude: float = Query(..., ge=-180, le=180, description="User longitude"),
    radius: int = Query(10000, ge=100, le=50000, description="Search radius in meters (default: 10km)")
):
    """
    Get nearby emergency healthcare facilities
    
    Searches specifically for hospitals with emergency departments.
    Wider search radius (default 10km) for emergency situations.
    
    Returns facilities marked as emergency or hospitals that typically provide
    emergency services according to OpenStreetMap data.
    
    **IMPORTANT**: Always call emergency services (108 in India) for life-threatening situations.
    """
    try:
        facilities = await healthcare_facilities_service.search_emergency_facilities(
            latitude=latitude,
            longitude=longitude,
            radius=radius
        )
        
        return {
            "success": True,
            "count": len(facilities),
            "facilities": facilities,
            "emergency_number": "108",
            "warning": "For life-threatening emergencies, call 108 immediately",
            "search_location": {
                "latitude": latitude,
                "longitude": longitude,
                "radius": radius
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting emergency facilities: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve emergency facilities. Please try again."
        )


@router.get("/directions")
async def get_directions(
    dest_lat: float = Query(..., description="Destination latitude"),
    dest_lon: float = Query(..., description="Destination longitude"),
    origin_lat: Optional[float] = Query(None, description="Origin latitude (optional)"),
    origin_lon: Optional[float] = Query(None, description="Origin longitude (optional)")
):
    """
    Get directions URL for Google Maps
    
    Returns a Google Maps URL that opens directions to the specified destination.
    If origin coordinates are provided, sets them as starting point.
    Otherwise, Google Maps will use the user's current location.
    """
    try:
        directions_url = healthcare_facilities_service.get_directions_url(
            dest_lat=dest_lat,
            dest_lon=dest_lon,
            origin_lat=origin_lat,
            origin_lon=origin_lon
        )
        
        return {
            "success": True,
            "directions_url": directions_url
        }
        
    except Exception as e:
        logger.error(f"Error generating directions: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to generate directions."
        )
