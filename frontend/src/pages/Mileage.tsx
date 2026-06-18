import { useEffect, useState } from 'react';

import AppShell from '../components/AppShell';
import { apiFetch } from '../services/api';
import { formatCurrency, formatDate } from '../utils/formatters';

import {
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonButton,
  IonInput,
  IonText,
  IonSpinner,
  IonGrid,
  IonRow,
  IonCol,
  IonChip
} from '@ionic/react';

const IRS_MILEAGE_RATE = 0.67;

const Mileage: React.FC = () => {
  const [mileageLogs, setMileageLogs] = useState<any[]>([]);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const [showForm, setShowForm] = useState(false);

  const [tripDate, setTripDate] = useState('');
  const [startLocation, setStartLocation] = useState('');
  const [endLocation, setEndLocation] = useState('');
  const [businessPurpose, setBusinessPurpose] = useState('');
  const [milesDriven, setMilesDriven] = useState('');

  const loadMileage = async () => {
    try {
      setLoading(true);
      setMessage('');

      const data = await apiFetch('/mileage');

      setMileageLogs(data.mileage_logs || []);
    } catch (error: any) {
      setMessage(error.message || 'Could not load mileage logs.');
    } finally {
      setLoading(false);
    }
  };

  const validateForm = () => {
    if (!tripDate) return 'Trip date is required.';
    if (!startLocation.trim()) return 'Starting location is required.';
    if (!endLocation.trim()) return 'Destination is required.';
    if (!businessPurpose.trim()) return 'Business purpose is required.';
    if (!milesDriven || Number(milesDriven) <= 0)
      return 'Miles driven must be greater than zero.';

    return '';
  };

  const resetForm = () => {
    setTripDate('');
    setStartLocation('');
    setEndLocation('');
    setBusinessPurpose('');
    setMilesDriven('');
  };

  const addMileageLog = async () => {
    const validationError = validateForm();

    if (validationError) {
      setMessage(validationError);
      return;
    }

    try {
      setSaving(true);
      setMessage('');

      const data = await apiFetch('/mileage', {
        method: 'POST',
        body: JSON.stringify({
          trip_date: tripDate,
          start_location: startLocation,
          end_location: endLocation,
          business_purpose: businessPurpose,
          miles_driven: parseFloat(milesDriven)
        })
      });

      setMessage(data.message || 'Mileage log added.');

      resetForm();
      setShowForm(false);

      await loadMileage();
    } catch (error: any) {
      setMessage(error.message || 'Could not save mileage log.');
    } finally {
      setSaving(false);
    }
  };

  useEffect(() => {
    loadMileage();
  }, []);

  const totalMiles = mileageLogs.reduce(
    (sum, log) => sum + Number(log.miles_driven || 0),
    0
  );

  const estimatedDeduction = totalMiles * IRS_MILEAGE_RATE;

  return (
    <AppShell title="Mileage Tracking">
      {message && (
        <IonText
          color={
            message.toLowerCase().includes('could not') ||
            message.toLowerCase().includes('required')
              ? 'danger'
              : 'success'
          }
        >
          <p>{message}</p>
        </IonText>
      )}

      <IonGrid>
        <IonRow>
          <IonCol size="12" sizeMd="4">
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>Total Miles</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <h1>{totalMiles.toFixed(1)}</h1>
              </IonCardContent>
            </IonCard>
          </IonCol>

          <IonCol size="12" sizeMd="4">
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>Mileage Deduction</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <h1>
                  {formatCurrency(estimatedDeduction)}
                </h1>
              </IonCardContent>
            </IonCard>
          </IonCol>

          <IonCol size="12" sizeMd="4">
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>IRS Rate</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <IonChip color="success">
                  ${IRS_MILEAGE_RATE}/mile
                </IonChip>
              </IonCardContent>
            </IonCard>
          </IonCol>
        </IonRow>
      </IonGrid>

      <IonCard>
        <IonCardHeader>
          <IonCardTitle>Mileage Controls</IonCardTitle>
        </IonCardHeader>

        <IonCardContent>
          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeMd="6">
                <IonButton
                  expand="block"
                  onClick={() => setShowForm(!showForm)}
                >
                  {showForm
                    ? 'Hide Mileage Form'
                    : '+ Add Mileage Log'}
                </IonButton>
              </IonCol>

              <IonCol size="12" sizeMd="6">
                <IonButton
                  expand="block"
                  onClick={loadMileage}
                >
                  Refresh Mileage
                </IonButton>
              </IonCol>
            </IonRow>
          </IonGrid>
        </IonCardContent>
      </IonCard>

      {showForm && (
        <IonCard>
          <IonCardHeader>
            <IonCardTitle>Add Mileage Log</IonCardTitle>
          </IonCardHeader>

          <IonCardContent>
            <IonInput
              label="Trip Date"
              labelPlacement="stacked"
              type="date"
              value={tripDate}
              onIonInput={(e) => setTripDate(e.detail.value!)}
            />

            <IonInput
              label="Start Location"
              labelPlacement="stacked"
              value={startLocation}
              onIonInput={(e) => setStartLocation(e.detail.value!)}
            />

            <IonInput
              label="Destination"
              labelPlacement="stacked"
              value={endLocation}
              onIonInput={(e) => setEndLocation(e.detail.value!)}
            />

            <IonInput
              label="Business Purpose"
              labelPlacement="stacked"
              value={businessPurpose}
              onIonInput={(e) => setBusinessPurpose(e.detail.value!)}
            />

            <IonInput
              label="Miles Driven"
              labelPlacement="stacked"
              type="number"
              value={milesDriven}
              onIonInput={(e) => setMilesDriven(e.detail.value!)}
            />

            <br />

            <IonButton
              expand="block"
              onClick={addMileageLog}
              disabled={saving}
            >
              {saving ? 'Saving...' : 'Save Mileage Log'}
            </IonButton>
          </IonCardContent>
        </IonCard>
      )}

      {loading && (
        <div style={{ textAlign: 'center', marginTop: '40px' }}>
          <IonSpinner />
          <p>Loading mileage logs...</p>
        </div>
      )}

      {!loading && mileageLogs.length === 0 && (
        <IonCard>
          <IonCardHeader>
            <IonCardTitle>No Mileage Logs Yet</IonCardTitle>
          </IonCardHeader>

          <IonCardContent>
            Start tracking business travel to maximize your deductions.
          </IonCardContent>
        </IonCard>
      )}

      {!loading &&
        mileageLogs.map((log) => (
          <IonCard key={log.mileage_id}>
            <IonCardHeader>
              <IonCardTitle>
                {formatDate(log.trip_date)}
              </IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <p>
                <strong>Route:</strong>{' '}
                {log.start_location} → {log.end_location}
              </p>

              <p>
                <strong>Purpose:</strong>{' '}
                {log.business_purpose}
              </p>

              <p>
                <strong>Miles:</strong>{' '}
                {Number(log.miles_driven).toFixed(1)}
              </p>

              <p>
                <strong>Estimated Deduction:</strong>{' '}
                {formatCurrency(
                  Number(log.miles_driven) *
                    IRS_MILEAGE_RATE
                )}
              </p>
            </IonCardContent>
          </IonCard>
        ))}
    </AppShell>
  );
};

export default Mileage;