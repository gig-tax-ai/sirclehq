import { useEffect, useState } from 'react';

import AppShell from '../components/AppShell';
import { apiFetch, apiFormFetch } from '../services/api';
import { formatCurrency, formatDate } from '../utils/formatters';

import {
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonButton,
  IonText,
  IonSpinner,
  IonSelect,
  IonSelectOption,
  IonGrid,
  IonRow,
  IonCol
} from '@ionic/react';

const ReceiptUpload: React.FC = () => {
  const [transactions, setTransactions] = useState<any[]>([]);
  const [transactionId, setTransactionId] = useState('');
  const [file, setFile] = useState<File | null>(null);

  const [message, setMessage] = useState('');
  const [loadingTransactions, setLoadingTransactions] = useState(true);
  const [uploading, setUploading] = useState(false);

  const loadTransactions = async () => {
    try {
      setLoadingTransactions(true);
      setMessage('');

      const data = await apiFetch('/transactions');

      setTransactions(data.transactions || []);
    } catch (error: any) {
      setMessage(error.message || 'Could not load transactions.');
    } finally {
      setLoadingTransactions(false);
    }
  };

  const validateUpload = () => {
    if (!file) return 'Please select a receipt image or PDF.';

    const allowedTypes = [
      'image/jpeg',
      'image/png',
      'image/webp',
      'application/pdf'
    ];

    if (!allowedTypes.includes(file.type)) {
      return 'Only JPG, PNG, WEBP, or PDF receipts are allowed.';
    }

    const maxSizeMb = 10;
    const maxSizeBytes = maxSizeMb * 1024 * 1024;

    if (file.size > maxSizeBytes) {
      return `Receipt file must be under ${maxSizeMb}MB.`;
    }

    return '';
  };

  const uploadReceipt = async () => {
    const validationError = validateUpload();

    if (validationError) {
      setMessage(validationError);
      return;
    }

    try {
      setUploading(true);
      setMessage('');

      const formData = new FormData();

      if (transactionId) {
        formData.append('transaction_id', transactionId);
      }

      formData.append('file', file as File);

      const data = await apiFormFetch('/upload-receipt', formData);

      setMessage(data.message || 'Receipt uploaded successfully.');
      setTransactionId('');
      setFile(null);

      const fileInput = document.getElementById(
        'receipt-file-input'
      ) as HTMLInputElement | null;

      if (fileInput) {
        fileInput.value = '';
      }
    } catch (error: any) {
      setMessage(error.message || 'Receipt upload failed.');
    } finally {
      setUploading(false);
    }
  };

  useEffect(() => {
    loadTransactions();
  }, []);

  return (
    <AppShell title="Upload Receipt">
      {message && (
        <IonText
          color={
            message.toLowerCase().includes('failed') ||
            message.toLowerCase().includes('could not') ||
            message.toLowerCase().includes('only') ||
            message.toLowerCase().includes('please')
              ? 'danger'
              : 'success'
          }
        >
          <p>{message}</p>
        </IonText>
      )}

      <IonCard>
        <IonCardHeader>
          <IonCardTitle>Upload Receipt</IonCardTitle>
        </IonCardHeader>

        <IonCardContent>
          <p>
            Attach a receipt to an existing transaction, or upload it without a
            transaction and create one later from OCR.
          </p>

          {loadingTransactions && (
            <div style={{ textAlign: 'center', marginTop: '20px' }}>
              <IonSpinner />
              <p>Loading transactions...</p>
            </div>
          )}

          {!loadingTransactions && (
            <>
              <IonSelect
                label="Optional Transaction"
                labelPlacement="stacked"
                placeholder="Choose transaction, or leave blank"
                value={transactionId}
                onIonChange={(e) => setTransactionId(e.detail.value)}
              >
                <IonSelectOption value="">
                  No transaction selected
                </IonSelectOption>

                {transactions.map((transaction) => (
                  <IonSelectOption
                    key={transaction.transaction_id}
                    value={transaction.transaction_id}
                  >
                    {formatDate(transaction.transaction_date)} -{' '}
                    {transaction.merchant_name} -{' '}
                    {formatCurrency(transaction.amount)}
                  </IonSelectOption>
                ))}
              </IonSelect>

              <br />

              <IonGrid>
                <IonRow>
                  <IonCol size="12">
                    <input
                      id="receipt-file-input"
                      type="file"
                      accept="image/jpeg,image/png,image/webp,application/pdf"
                      onChange={(e) => {
                        if (e.target.files && e.target.files.length > 0) {
                          setFile(e.target.files[0]);
                        }
                      }}
                    />
                  </IonCol>
                </IonRow>

                {file && (
                  <IonRow>
                    <IonCol size="12">
                      <p>
                        <strong>Selected File:</strong> {file.name}
                      </p>
                      <p>
                        <strong>Size:</strong>{' '}
                        {(file.size / 1024 / 1024).toFixed(2)} MB
                      </p>
                    </IonCol>
                  </IonRow>
                )}
              </IonGrid>

              <IonButton
                expand="block"
                onClick={uploadReceipt}
                disabled={uploading}
              >
                {uploading ? 'Uploading...' : 'Upload Receipt'}
              </IonButton>

              <IonButton
                expand="block"
                fill="outline"
                routerLink="/receipts"
              >
                View Receipts
              </IonButton>
            </>
          )}
        </IonCardContent>
      </IonCard>
    </AppShell>
  );
};

export default ReceiptUpload;