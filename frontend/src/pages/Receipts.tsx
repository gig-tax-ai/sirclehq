import { useEffect, useState } from 'react';

import AppShell from '../components/AppShell';
import { apiFetch } from '../services/api';
import { formatDate } from '../utils/formatters';

import {
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonButton,
  IonText,
  IonSpinner,
  IonChip,
  IonGrid,
  IonRow,
  IonCol
} from '@ionic/react';

const Receipts: React.FC = () => {
  const [receipts, setReceipts] = useState<any[]>([]);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const loadReceipts = async () => {
    try {
      setLoading(true);
      setMessage('');

      const data = await apiFetch('/receipts');

      setReceipts(data.receipts || []);
    } catch (error: any) {
      setMessage(error.message || 'Could not load receipts.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadReceipts();
  }, []);

  return (
    <AppShell title="Receipts">
      {message && (
        <IonText color="danger">
          <p>{message}</p>
        </IonText>
      )}

      <IonCard>
        <IonCardHeader>
          <IonCardTitle>Receipt Center</IonCardTitle>
        </IonCardHeader>

        <IonCardContent>
          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeMd="6">
                <IonButton expand="block" routerLink="/receipt-upload">
                  Upload Receipt
                </IonButton>
              </IonCol>

              <IonCol size="12" sizeMd="6">
                <IonButton expand="block" onClick={loadReceipts}>
                  Refresh Receipts
                </IonButton>
              </IonCol>
            </IonRow>
          </IonGrid>
        </IonCardContent>
      </IonCard>

      {loading && (
        <div style={{ textAlign: 'center', marginTop: '40px' }}>
          <IonSpinner />
          <p>Loading receipts...</p>
        </div>
      )}

      {!loading && receipts.length === 0 && (
        <IonCard>
          <IonCardHeader>
            <IonCardTitle>No Receipts Yet</IonCardTitle>
          </IonCardHeader>

          <IonCardContent>
            Upload a receipt image or PDF to begin OCR processing and transaction matching.
          </IonCardContent>
        </IonCard>
      )}

      {!loading && receipts.map((receipt) => (
        <IonCard key={receipt.receipt_id}>
          <IonCardHeader>
            <IonCardTitle>
              {receipt.merchant_name || 'Unprocessed Receipt'}
            </IonCardTitle>
          </IonCardHeader>

          <IonCardContent>
            <IonGrid>
              <IonRow>
                <IonCol size="12" sizeMd="6">
                  <p>
                    <strong>Date:</strong>{' '}
                    {receipt.transaction_date
                      ? formatDate(receipt.transaction_date)
                      : 'Not Detected'}
                  </p>

                  <p>
                    <strong>Transaction:</strong>{' '}
                    {receipt.transaction_id || 'Not Linked'}
                  </p>
                </IonCol>

                <IonCol size="12" sizeMd="6">
                  <p><strong>OCR Status:</strong></p>

                  <IonChip
                    color={
                      receipt.ocr_status === 'Completed'
                        ? 'success'
                        : receipt.ocr_status === 'Failed'
                          ? 'danger'
                          : 'warning'
                    }
                  >
                    {receipt.ocr_status || 'Pending'}
                  </IonChip>
                </IonCol>
              </IonRow>
            </IonGrid>

            <IonButton
              expand="block"
              routerLink={`/receipt/${receipt.receipt_id}`}
            >
              View / Process Receipt
            </IonButton>
          </IonCardContent>
        </IonCard>
      ))}
    </AppShell>
  );
};

export default Receipts;