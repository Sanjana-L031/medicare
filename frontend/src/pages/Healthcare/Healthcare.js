import React, { useState, useEffect } from 'react';
import { useSearchParams } from 'react-router-dom';
import { useLanguage } from '../../context/LanguageContext';
import { healthProfileAPI, healthcareAPI } from '../../services/api';
import styles from './Healthcare.module.css';

const Healthcare = () => {
  const { t } = useLanguage();
  const [searchParams] = useSearchParams();
  const [activeTab, setActiveTab] = useState(searchParams.get('tab') || 'nearby');
  
  // Data states
  const [facilities, setFacilities] = useState([]);
  const [emergencyContact, setEmergencyContact] = useState(null);
  
  // Location states
  const [userLocation, setUserLocation] = useState(null);
  const [manualLocation, setManualLocation] = useState({ lat: '', lon: '', city: '' });
  const [showManualInput, setShowManualInput] = useState(false);
  
  // Filter & Search states
  const [filterType, setFilterType] = useState('all');
  const [searchRadius, setSearchRadius] = useState(5000);
  
  // UI states
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [selectedFacility, setSelectedFacility] = useState(null);
  const [showMap, setShowMap] = useState(true);

  const handleEmergencyTab = () => {
    if (userLocation) {
      searchEmergencyFacilities(userLocation.latitude, userLocation.longitude);
    } else {
      requestLocation();
    }
  };

  useEffect(() => {
    const tab = searchParams.get('tab') || 'nearby';
    setActiveTab(tab);
    
    if (tab === 'emergency') {
      handleEmergencyTab();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [searchParams]);

  useEffect(() => {
    fetchEmergencyContact();
  }, []);

  const fetchEmergencyContact = async () => {
    try {
      const response = await healthProfileAPI.get();
      if (response.data?.emergency_contact) {
        setEmergencyContact(response.data.emergency_contact);
      }
    } catch (err) {
      console.error('Error fetching emergency contact:', err);
    }
  };

  const requestLocation = () => {
    if (!navigator.geolocation) {
      setError(t('healthcare.locationError') || 'Geolocation is not supported by your browser');
      setShowManualInput(true);
      return;
    }

    setLoading(true);
    setError(null);

    navigator.geolocation.getCurrentPosition(
      (position) => {
        const location = {
          latitude: position.coords.latitude,
          longitude: position.coords.longitude,
          accuracy: position.coords.accuracy
        };
        setUserLocation(location);
        setShowManualInput(false);
        
        if (activeTab === 'emergency') {
          searchEmergencyFacilities(location.latitude, location.longitude);
        } else {
          searchNearbyFacilities(location.latitude, location.longitude);
        }
      },
      (error) => {
        console.error('Error getting location:', error);
        let errorMessage = t('healthcare.locationError') || 'Unable to retrieve your location';
        
        switch(error.code) {
          case error.PERMISSION_DENIED:
            errorMessage = 'Location permission denied. Please enable location access or use manual location entry.';
            setShowManualInput(true);
            break;
          case error.POSITION_UNAVAILABLE:
            errorMessage = 'Location information is unavailable. Please try manual location entry.';
            setShowManualInput(true);
            break;
          case error.TIMEOUT:
            errorMessage = 'Location request timed out. Please try again.';
            break;
          default:
            errorMessage = 'An unknown error occurred. Please try manual location entry.';
            setShowManualInput(true);
        }
        
        setError(errorMessage);
        setLoading(false);
      },
      {
        enableHighAccuracy: true,
        timeout: 10000,
        maximumAge: 300000
      }
    );
  };

  const handleManualSearch = () => {
    const lat = parseFloat(manualLocation.lat);
    const lon = parseFloat(manualLocation.lon);

    if (isNaN(lat) || isNaN(lon) || lat < -90 || lat > 90 || lon < -180 || lon > 180) {
      setError('Please enter valid coordinates (Latitude: -90 to 90, Longitude: -180 to 180)');
      return;
    }

    const location = {
      latitude: lat,
      longitude: lon
    };
    setUserLocation(location);
    setError(null);
    
    if (activeTab === 'emergency') {
      searchEmergencyFacilities(lat, lon);
    } else {
      searchNearbyFacilities(lat, lon);
    }
  };

  const searchNearbyFacilities = async (latitude, longitude, type = null) => {
    try {
      setLoading(true);
      setError(null);

      const facilityType = type === 'all' ? null : type;
      const params = new URLSearchParams({
        latitude: latitude.toString(),
        longitude: longitude.toString(),
        radius: searchRadius.toString()
      });

      if (facilityType) {
        params.append('facility_type', facilityType);
      }

      const response = await healthcareAPI.getNearby({
        latitude: latitude.toString(),
        longitude: longitude.toString(),
        radius: searchRadius.toString(),
        ...(facilityType && { facility_type: facilityType })
      });

      setFacilities(response.data.facilities || []);
      
      if (response.data.facilities.length === 0) {
        setError('No facilities found in this area. Try increasing the search radius.');
      }

    } catch (err) {
      console.error('Error searching facilities:', err);
      setError('Failed to search for facilities. Please try again.');
      setFacilities([]);
    } finally {
      setLoading(false);
    }
  };

  const searchEmergencyFacilities = async (latitude, longitude) => {
    try {
      setLoading(true);
      setError(null);

      const response = await healthcareAPI.getEmergency({
        latitude,
        longitude,
        radius: 10000
      });

      setFacilities(response.data.facilities || []);
      
      if (response.data.facilities.length === 0) {
        setError('No emergency facilities found nearby. Please call 108 for immediate assistance.');
      }

    } catch (err) {
      console.error('Error searching emergency facilities:', err);
      setError('Failed to search for emergency facilities. Please call 108 for immediate help.');
      setFacilities([]);
    } finally {
      setLoading(false);
    }
  };

  const handleFilterChange = (type) => {
    setFilterType(type);
    if (userLocation) {
      searchNearbyFacilities(
        userLocation.latitude,
        userLocation.longitude,
        type
      );
    }
  };

  const callFacility = (phone) => {
    if (phone) {
      window.location.href = `tel:${phone}`;
    }
  };

  const getDirections = (facility) => {
    const url = userLocation
      ? `https://www.google.com/maps/dir/${userLocation.latitude},${userLocation.longitude}/${facility.latitude},${facility.longitude}`
      : `https://www.google.com/maps/dir/?api=1&destination=${facility.latitude},${facility.longitude}`;
    
    window.open(url, '_blank');
  };

  const openWebsite = (website) => {
    if (website) {
      const url = website.startsWith('http') ? website : `https://${website}`;
      window.open(url, '_blank');
    }
  };

  const renderMap = () => {
    if (!userLocation || facilities.length === 0) return null;

    return (
      <div className={styles.mapContainer}>
        <div className={styles.mapHeader}>
          <h3>📍 Map View</h3>
          <button 
            className={styles.toggleMapBtn}
            onClick={() => setShowMap(!showMap)}
          >
            {showMap ? '📋 List View' : '🗺️ Map View'}
          </button>
        </div>
        
        {showMap && (
          <div className={styles.mapFrame}>
            <div className={styles.staticMap}>
              <div className={styles.userMarker}>
                <span className={styles.markerIcon}>📍</span>
                <span className={styles.markerLabel}>You</span>
              </div>
              {facilities.slice(0, 10).map((facility, index) => (
                <div 
                  key={facility.id}
                  className={styles.facilityMarker}
                  style={{
                    top: `${20 + (index % 3) * 25}%`,
                    left: `${30 + (index % 4) * 15}%`
                  }}
                  onClick={() => setSelectedFacility(facility)}
                >
                  <span className={styles.markerIcon}>
                    {facility.type === 'Hospital' ? '🏥' : 
                     facility.type === 'Clinic' ? '⚕️' : 
                     facility.type === 'Pharmacy' ? '💊' : 
                     facility.type === 'Diagnostic Center' ? '🔬' : '🏥'}
                  </span>
                  <span className={styles.markerLabel}>{facility.name}</span>
                </div>
              ))}
              <div className={styles.mapInfo}>
                <a 
                  href={`https://www.google.com/maps/@${userLocation.latitude},${userLocation.longitude},14z`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className={styles.openFullMap}
                >
                  🗺️ Open in Google Maps
                </a>
              </div>
            </div>
          </div>
        )}
      </div>
    );
  };

  const renderFacilityCard = (facility) => {
    return (
      <div key={facility.id} className={styles.facilityCard}>
        <div className={styles.facilityHeader}>
          <div className={styles.facilityTitle}>
            <h3>{facility.name}</h3>
            <span className={`${styles.typeBadge} ${styles[facility.amenity || 'default']}`}>
              {facility.type}
            </span>
          </div>
        </div>

        <div className={styles.facilityDetails}>
          {facility.distance_text && (
            <div className={styles.distance}>
              <span className={styles.icon}>📍</span>
              <span>{facility.distance_text} away</span>
            </div>
          )}

          {facility.address && (
            <div className={styles.detailItem}>
              <span className={styles.icon}>📮</span>
              <span>{facility.address}</span>
            </div>
          )}

          {facility.phone && (
            <div className={styles.detailItem}>
              <span className={styles.icon}>📞</span>
              <span>{facility.phone}</span>
            </div>
          )}

          {facility.opening_hours && (
            <div className={styles.detailItem}>
              <span className={styles.icon}>🕐</span>
              <span className={facility.is_open ? styles.open : styles.closed}>
                {facility.opening_hours}
              </span>
            </div>
          )}

          {facility.services && facility.services.length > 0 && (
            <div className={styles.services}>
              <span className={styles.icon}>⚕️</span>
              <span className={styles.servicesList}>
                {facility.services.join(', ')}
              </span>
            </div>
          )}

          {facility.emergency && (
            <div className={styles.emergencyBadge}>
              <span>🚨</span>
              <span>Emergency Services</span>
            </div>
          )}

          {facility.wheelchair && (
            <div className={styles.accessibilityBadge}>
              <span>♿</span>
              <span>Accessible</span>
            </div>
          )}
        </div>

        <div className={styles.facilityActions}>
          {facility.phone && (
            <button
              className={styles.actionBtn}
              onClick={() => callFacility(facility.phone)}
              title={t('healthcare.call')}
            >
              📞 {t('healthcare.call')}
            </button>
          )}
          <button
            className={styles.actionBtn}
            onClick={() => getDirections(facility)}
            title={t('healthcare.getDirections')}
          >
            🗺️ {t('healthcare.getDirections')}
          </button>
          <button
            className={styles.actionBtn}
            onClick={() => setSelectedFacility(facility)}
            title={t('healthcare.viewDetails')}
          >
            ℹ️ {t('healthcare.viewDetails')}
          </button>
          {facility.website && (
            <button
              className={styles.actionBtn}
              onClick={() => openWebsite(facility.website)}
              title={t('healthcare.viewDetails')}
            >
              🌐 {t('healthcare.viewDetails')}
            </button>
          )}
        </div>
      </div>
    );
  };

  const renderNearbyTab = () => {
    return (
      <div className={styles.nearbySection}>
        <div className={styles.searchControls}>
          <div className={styles.locationSection}>
            {!userLocation ? (
              <div className={styles.locationButtons}>
                <button
                  className={styles.locationBtn}
                  onClick={requestLocation}
                  disabled={loading}
                >
                  📍 {loading ? 'Getting Location...' : 'Use My Location'}
                </button>
                <button
                  className={styles.manualBtn}
                  onClick={() => setShowManualInput(!showManualInput)}
                >
                  {showManualInput ? '✕ Cancel' : '📝 Enter Manually'}
                </button>
              </div>
            ) : (
              <div className={styles.locationDisplay}>
                <span className={styles.locationIcon}>✅</span>
                <span>Location: {userLocation.latitude.toFixed(4)}, {userLocation.longitude.toFixed(4)}</span>
                <button
                  className={styles.changeLocationBtn}
                  onClick={() => {
                    setUserLocation(null);
                    setFacilities([]);
                  }}
                >
                  Change
                </button>
              </div>
            )}
          </div>

          {showManualInput && !userLocation && (
            <div className={styles.manualInput}>
              <div className={styles.manualInputGroup}>
                <input
                  type="number"
                  placeholder="Latitude (e.g., 28.6139)"
                  value={manualLocation.lat}
                  onChange={(e) => setManualLocation({ ...manualLocation, lat: e.target.value })}
                  step="0.0001"
                />
                <input
                  type="number"
                  placeholder="Longitude (e.g., 77.2090)"
                  value={manualLocation.lon}
                  onChange={(e) => setManualLocation({ ...manualLocation, lon: e.target.value })}
                  step="0.0001"
                />
                <button
                  className={styles.searchManualBtn}
                  onClick={handleManualSearch}
                  disabled={!manualLocation.lat || !manualLocation.lon}
                >
                  Search
                </button>
              </div>
              <p className={styles.manualHint}>
                💡 Enter your coordinates (e.g., Delhi: 28.6139, 77.2090)
              </p>
            </div>
          )}

          {userLocation && (
            <>
              <div className={styles.filters}>
                <button
                  className={`${styles.filterBtn} ${filterType === 'all' ? styles.active : ''}`}
                  onClick={() => handleFilterChange('all')}
                >
                  All Facilities
                </button>
                <button
                  className={`${styles.filterBtn} ${filterType === 'hospital' ? styles.active : ''}`}
                  onClick={() => handleFilterChange('hospital')}
                >
                  🏥 Hospitals
                </button>
                <button
                  className={`${styles.filterBtn} ${filterType === 'clinic' ? styles.active : ''}`}
                  onClick={() => handleFilterChange('clinic')}
                >
                  ⚕️ Clinics
                </button>
                <button
                  className={`${styles.filterBtn} ${filterType === 'pharmacy' ? styles.active : ''}`}
                  onClick={() => handleFilterChange('pharmacy')}
                >
                  💊 Pharmacies
                </button>
                <button
                  className={`${styles.filterBtn} ${filterType === 'diagnostic' ? styles.active : ''}`}
                  onClick={() => handleFilterChange('diagnostic')}
                >
                  🔬 Diagnostic
                </button>
              </div>

              <div className={styles.radiusControl}>
                <label>Search Radius:</label>
                <select
                  value={searchRadius}
                  onChange={(e) => {
                    const newRadius = parseInt(e.target.value);
                    setSearchRadius(newRadius);
                    searchNearbyFacilities(
                      userLocation.latitude,
                      userLocation.longitude,
                      filterType === 'all' ? null : filterType
                    );
                  }}
                >
                  <option value={1000}>1 km</option>
                  <option value={2000}>2 km</option>
                  <option value={5000}>5 km</option>
                  <option value={10000}>10 km</option>
                  <option value={20000}>20 km</option>
                  <option value={50000}>50 km</option>
                </select>
              </div>
            </>
          )}
        </div>

        <div className={styles.privacyNotice}>
          <span className={styles.privacyIcon}>🔒</span>
          <span>Your location is only used to find nearby facilities and is not stored.</span>
        </div>

        {error && (
          <div className={styles.error}>
            <span className={styles.errorIcon}>⚠️</span>
            <span>{error}</span>
          </div>
        )}

        {loading && (
          <div className={styles.loading}>
            <div className={styles.spinner}></div>
            <p>Searching for healthcare facilities...</p>
          </div>
        )}

        {!loading && userLocation && facilities.length > 0 && (
          <>
            {renderMap()}
            <div className={styles.results}>
              <h2>Found {facilities.length} {filterType === 'all' ? 'Facilities' : `${filterType.charAt(0).toUpperCase() + filterType.slice(1)}s`}</h2>
              <div className={styles.facilityGrid}>
                {facilities.map(renderFacilityCard)}
              </div>
            </div>
          </>
        )}

        {!loading && userLocation && facilities.length === 0 && !error && (
          <div className={styles.emptyState}>
            <span className={styles.emptyIcon}>🔍</span>
            <p>No facilities found in this area</p>
            <p className={styles.subtext}>Try increasing the search radius or changing filters</p>
          </div>
        )}

        {!loading && !userLocation && (
          <div className={styles.emptyState}>
            <span className={styles.emptyIcon}>📍</span>
            <p>Allow location access to find nearby healthcare facilities</p>
            <p className={styles.subtext}>Or enter your coordinates manually above</p>
          </div>
        )}
      </div>
    );
  };

  const renderEmergencyTab = () => {
    return (
      <div className={styles.emergencySection}>
        <div className={styles.emergencyHeader}>
          <div className={styles.emergencyWarning}>
            <span className={styles.warningIcon}>🚨</span>
            <div>
              <h2>Emergency Assistance</h2>
              <p>For life-threatening emergencies, call immediately</p>
            </div>
          </div>

          <div className={styles.emergencyCallButtons}>
            <a href="tel:108" className={styles.emergencyCallBtn}>
              <span className={styles.callIcon}>🚑</span>
              <div>
                <div className={styles.callLabel}>Ambulance</div>
                <div className={styles.callNumber}>108</div>
              </div>
            </a>
            <a href="tel:100" className={styles.emergencyCallBtn}>
              <span className={styles.callIcon}>👮</span>
              <div>
                <div className={styles.callLabel}>Police</div>
                <div className={styles.callNumber}>100</div>
              </div>
            </a>
          </div>
        </div>

        {emergencyContact && (
          <div className={styles.savedContact}>
            <h3>📞 Your Emergency Contact</h3>
            <div className={styles.contactCard}>
              <div className={styles.contactInfo}>
                <div><strong>{emergencyContact.name}</strong></div>
                <div>{emergencyContact.relationship}</div>
                <div>{emergencyContact.phone}</div>
              </div>
              <a 
                href={`tel:${emergencyContact.phone}`}
                className={styles.callContactBtn}
              >
                📞 Call
              </a>
            </div>
          </div>
        )}

        <div className={styles.emergencyFacilities}>
          <h3>🏥 Nearby Emergency Facilities</h3>
          
          {!userLocation && (
            <button
              className={styles.locationBtn}
              onClick={requestLocation}
              disabled={loading}
            >
              📍 {loading ? 'Getting Location...' : 'Find Emergency Hospitals'}
            </button>
          )}

          {loading && (
            <div className={styles.loading}>
              <div className={styles.spinner}></div>
              <p>Finding emergency facilities...</p>
            </div>
          )}

          {error && (
            <div className={styles.error}>
              <span className={styles.errorIcon}>⚠️</span>
              <span>{error}</span>
            </div>
          )}

          {!loading && facilities.length > 0 && (
            <>
              {renderMap()}
              <div className={styles.facilityGrid}>
                {facilities.map(renderFacilityCard)}
              </div>
            </>
          )}

          {!loading && userLocation && facilities.length === 0 && !error && (
            <div className={styles.emptyState}>
              <span className={styles.emptyIcon}>🏥</span>
              <p>No emergency facilities found nearby</p>
              <p className={styles.subtext}>Please call 108 for immediate assistance</p>
            </div>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className={styles.healthcare}>
      <div className={styles.pageHeader}>
        <h1>🏥 {t('healthcare.title')}</h1>
        <p className={styles.subtitle}>{t('healthcare.subtitle')}</p>
      </div>

      <div className={styles.tabs}>
        <button
          className={`${styles.tab} ${activeTab === 'nearby' ? styles.active : ''}`}
          onClick={() => setActiveTab('nearby')}
        >
          📍 {t('healthcare.tabs.nearby')}
        </button>
        <button
          className={`${styles.tab} ${activeTab === 'emergency' ? styles.active : ''}`}
          onClick={() => {
            setActiveTab('emergency');
            handleEmergencyTab();
          }}
        >
          🚨 {t('healthcare.tabs.emergency')}
        </button>
      </div>

      <div className={styles.tabContent}>
        {activeTab === 'nearby' && renderNearbyTab()}
        {activeTab === 'emergency' && renderEmergencyTab()}
      </div>

      {selectedFacility && (
        <div className={styles.modal} onClick={() => setSelectedFacility(null)}>
          <div className={styles.modalContent} onClick={(e) => e.stopPropagation()}>
            <div className={styles.modalHeader}>
              <h2>{selectedFacility.name}</h2>
              <button
                className={styles.closeBtn}
                onClick={() => setSelectedFacility(null)}
              >
                ×
              </button>
            </div>

            <div className={styles.modalBody}>
              <div className={styles.detailRow}>
                <strong>Type:</strong>
                <span>{selectedFacility.type}</span>
              </div>
              {selectedFacility.distance_text && (
                <div className={styles.detailRow}>
                  <strong>Distance:</strong>
                  <span>{selectedFacility.distance_text}</span>
                </div>
              )}
              {selectedFacility.address && (
                <div className={styles.detailRow}>
                  <strong>Address:</strong>
                  <span>{selectedFacility.address}</span>
                </div>
              )}
              {selectedFacility.phone && (
                <div className={styles.detailRow}>
                  <strong>Phone:</strong>
                  <span>{selectedFacility.phone}</span>
                </div>
              )}
              {selectedFacility.website && (
                <div className={styles.detailRow}>
                  <strong>Website:</strong>
                  <span>{selectedFacility.website}</span>
                </div>
              )}
              {selectedFacility.opening_hours && (
                <div className={styles.detailRow}>
                  <strong>Hours:</strong>
                  <span>{selectedFacility.opening_hours}</span>
                </div>
              )}
              {selectedFacility.operator && (
                <div className={styles.detailRow}>
                  <strong>Operator:</strong>
                  <span>{selectedFacility.operator}</span>
                </div>
              )}
              {selectedFacility.services && selectedFacility.services.length > 0 && (
                <div className={styles.detailRow}>
                  <strong>Services:</strong>
                  <span>{selectedFacility.services.join(', ')}</span>
                </div>
              )}
              {selectedFacility.emergency && (
                <div className={styles.badge}>
                  🚨 Emergency Services Available
                </div>
              )}
              {selectedFacility.wheelchair && (
                <div className={styles.badge}>
                  ♿ Wheelchair Accessible
                </div>
              )}
            </div>

            <div className={styles.modalActions}>
              {selectedFacility.phone && (
                <button
                  className={styles.modalActionBtn}
                  onClick={() => callFacility(selectedFacility.phone)}
                >
                  📞 Call
                </button>
              )}
              <button
                className={styles.modalActionBtn}
                onClick={() => getDirections(selectedFacility)}
              >
                🗺️ Get Directions
              </button>
              {selectedFacility.website && (
                <button
                  className={styles.modalActionBtn}
                  onClick={() => openWebsite(selectedFacility.website)}
                >
                  🌐 Visit Website
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default Healthcare;
