
import { useState } from 'react';
import axios from 'axios';
import { MapPin, LocateFixed } from 'lucide-react';
import './LocationModal.css';

const BACKEND_URL =
  import.meta.env.VITE_BACKEND_API_URL || 'http://127.0.0.1:8000';

function LocationModal({ token, currentUser, onClose, onSaved }) {
  const [address, setAddress] = useState(currentUser?.address || '');
  const [street, setStreet] = useState('');
  const [area, setArea] = useState('');
  const [city, setCity] = useState(currentUser?.city || '');
  const [pincode, setPincode] = useState('');
  const [latitude, setLatitude] = useState(currentUser?.latitude ?? '');
  const [longitude, setLongitude] = useState(currentUser?.longitude ?? '');
  const [loading, setLoading] = useState(false);
  const [locating, setLocating] = useState(false);
  const [error, setError] = useState('');

  const useCurrentLocation = () => {
    if (!navigator.geolocation) {
      setError('Your browser does not support location detection.');
      return;
    }

    setLocating(true);
    setError('');

    navigator.geolocation.getCurrentPosition(
      (position) => {
        setLatitude(position.coords.latitude);
        setLongitude(position.coords.longitude);
        setLocating(false);
      },
      () => {
        setError('Unable to access your location. Please allow location permission.');
        setLocating(false);
      },
      { enableHighAccuracy: true, timeout: 10000 }
    );
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

if (
  !address.trim() ||
  !street.trim() ||
  !area.trim() ||
  !city.trim() ||
  !/^\d{6}$/.test(pincode)
) {
  setError('Please complete all address fields and enter a valid 6-digit PIN code.');
  return;
}

const fullAddress = [
  address,
  street,
  area,
  city,
  pincode
].map(part => part.trim()).join(', ');

    if (
      latitude === '' ||
      longitude === '' ||
      !Number.isFinite(Number(latitude)) ||
      !Number.isFinite(Number(longitude)) ||
      Number(latitude) < -90 ||
      Number(latitude) > 90 ||
      Number(longitude) < -180 ||
      Number(longitude) > 180
    ) {
      setError('Please provide valid latitude and longitude. Use current location or enter them manually.');
      return;
    }

    setLoading(true);

    try {
      const response = await axios.patch(
        `${BACKEND_URL}/api/me/location`,
        {
          address: address.trim(),
          latitude: Number(latitude),
          longitude: Number(longitude)
        },
        {
          headers: {
            Authorization: `Bearer ${token}`
          }
        }
      );

      onSaved(response.data);
      onClose();
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Could not save your delivery location. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="location-overlay" onClick={onClose}>
      <div
        className="location-modal"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="location-heading">
          <div className="location-icon">
            <MapPin size={23} />
          </div>
          <div>
            <h2>Set delivery location</h2>
            <p>Where should we deliver your food?</p>
          </div>
        </div>

        
<form onSubmit={handleSubmit}>
  <label>House / Flat / Building</label>
  <input
    value={address}
    onChange={(e) => setAddress(e.target.value)}
    placeholder="e.g. Flat 204, ABC Apartments"
    maxLength={150}
    required
  />

  <label>Street / Road</label>
  <input
    value={street}
    onChange={(e) => setStreet(e.target.value)}
    placeholder="e.g. Central Avenue"
    required
  />

  <label>Area / Locality</label>
  <input
    value={area}
    onChange={(e) => setArea(e.target.value)}
    placeholder="e.g. Dharampeth"
    required
  />

  <label>City</label>
  <input
    value={city}
    onChange={(e) => setCity(e.target.value)}
    placeholder="e.g. Nagpur"
    required
  />

  <label>PIN Code</label>
  <input
    type="text"
    inputMode="numeric"
    value={pincode}
    onChange={(e) =>
      setPincode(e.target.value.replace(/\D/g, '').slice(0, 6))
    }
    placeholder="e.g. 440010"
    maxLength={6}
    pattern="[0-9]{6}"
    required
  />

  <button
    type="button"
    className="current-location-button"
    onClick={useCurrentLocation}
    disabled={locating}
  >
    <LocateFixed size={17} />
    {locating ? 'Detecting location...' : 'Use my current location'}
  </button>

  <div className="coordinate-fields">
    <div>
      <label>Latitude</label>
      <input
        type="number"
        step="any"
        value={latitude}
        onChange={(e) => setLatitude(e.target.value)}
        placeholder="e.g. 21.1458"
        required
      />
    </div>
    <div>
      <label>Longitude</label>
      <input
        type="number"
        step="any"
        value={longitude}
        onChange={(e) => setLongitude(e.target.value)}
        placeholder="e.g. 79.0882"
        required
      />
    </div>
  </div>

  <p className="location-hint">
    Current location fills in coordinates only. Please enter and verify your delivery address.
  </p>

  {error && <div className="location-error">{error}</div>}

  <div className="location-actions">
    <button
      type="button"
      className="location-cancel"
      onClick={onClose}
    >
      Cancel
    </button>
    <button
      type="submit"
      className="location-save"
      disabled={loading || locating}
    >
      {loading ? 'Saving...' : 'Save location'}
    </button>
  </div>
</form>

      </div>
    </div>
  );
}

export default LocationModal;
