import { useEffect, useState } from 'react';
import { useParams } from 'react-router';

import AppShell from '../components/AppShell';
import AppToast from '../components/AppToast';
import ConfirmDialog from '../components/ConfirmDialog';

import { useToast } from '../hooks/useToast';
import { useConfirm } from '../hooks/useConfirm';

import { apiFetch } from '../services/api';
import { formatCurrency, formatDate } from '../utils/formatters';

import {
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonButton,
  IonChip,
  IonGrid,
  IonRow,
  IonCol,
  IonInput,
  IonText
} from '@ionic/react';

const ReceiptDetail: React.FC = () => {
  const { receiptId } = useParams<{ receiptId: string }>();

  const [receipt, setReceipt] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [processingAction, setProcessingAction] = useState('');

  const [reviewedMerchantName, setReviewedMerchantName] = useState('');
  const [reviewedAmount, setReviewedAmount] = useState('');
  const [reviewedDate, setReviewedDate] = useState('');

  const {
    toastMessage,
    toastColor,
    showToast,
    showSuccess,
    showError,
    hideToast
  } = useToast();

  const {
    isOpen,
    confirmConfig,
    confirm,
    closeConfirm
  } = useConfirm();

  const syncReviewFields = (data: any) => {
    setReviewedMerchantName(
      data.reviewed_merchant_name ||
      data.receipt_merchant_name ||
      ''
    );

    setReviewedAmount(
      data.reviewed_amount !== null &&
      data.reviewed_amount !== undefined
        ? String(data.reviewed_amount)
        : data.receipt_amount !== null &&
          data.receipt_amount !== undefined
          ? String(data.receipt_amount)
          : ''
    );

    setReviewedDate(
      data.reviewed_date ||
      data.receipt_date ||
      ''
    );
  };

  const loadReceipt = async () => {
    try {
      setLoading(true);

      const data = await apiFetch(`/receipt/${receiptId}`);

      setReceipt(data);
      syncReviewFields(data);
    } catch (error: any) {
      showError(error.message || 'Could not load receipt.');
    } finally {
      setLoading(false);
    }
  };

  const runReceiptAction = async (
    endpoint: string,
    actionName: string
  ) => {
    try {
      setProcessingAction(actionName);

      const data = await apiFetch(endpoint, {
        method: 'POST'
      });

      showSuccess(data.message || `${actionName} completed.`);

      await loadReceipt();
    } catch (error: any) {
      showError(error.message || `${actionName} failed.`);
    } finally {
      setProcessingAction('');
    }
  };

  const saveReviewedFields = async () => {
    if (!reviewedMerchantName.trim()) {
      showError('Reviewed merchant name is required.');
      return;
    }

    if (!reviewedAmount || Number(reviewedAmount) <= 0) {
      showError('Reviewed amount must be greater than 0.');
      return;
    }

    if (!reviewedDate) {
      showError('Reviewed date is required.');
      return;
    }

    try {
      setProcessingAction('Save Review');

      const data = await apiFetch(`/receipt/${receiptId}/review`, {
        method: 'POST',
        body: JSON.stringify({
          reviewed_merchant_name: reviewedMerchantName.trim(),
          reviewed_amount: Number(reviewedAmount),
          reviewed_date: reviewedDate
        })
      });

      showSuccess(data.message || 'Reviewed receipt fields saved.');

      await loadReceipt();
    } catch (error: any) {
      showError(error.message || 'Could not save reviewed fields.');
    } finally {
      setProcessingAction('');
    }
  };

  useEffect(() => {
    loadReceipt();
  }, []);

  const isLocked = !!receipt?.receipt_locked || !!receipt?.transaction_id;
  const isReviewed = !!receipt?.reviewed_by_user;

  return (
    <AppShell
      title="Receipt Details"
      loading={loading}
      loadingMessage="Loading receipt details..."
    >
      <AppToast
        isOpen={showToast}
        message={toastMessage}
        color={toastColor}
        onDidDismiss={hideToast}
      />

      <ConfirmDialog
        isOpen={isOpen}
        header={confirmConfig.header}
        message={confirmConfig.message}
        confirmText={confirmConfig.confirmText}
        cancelText={confirmConfig.cancelText}
        onCancel={closeConfirm}
        onConfirm={() => {
          confirmConfig.onConfirm();
          closeConfirm();
        }}
      />

      {!receipt && (
        <IonCard>
          <IonCardHeader>
            <IonCardTitle>Receipt Not Found</IonCardTitle>
          </IonCardHeader>

          <IonCardContent>
            This receipt could not be loaded.
          </IonCardContent>
        </IonCard>
      )}

      {receipt && (
        <>
          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Receipt Workflow</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <IonGrid>
                <IonRow>
                  <IonCol size="12" sizeMd="6">
                    <IonButton
                      expand="block"
                      onClick={() =>
                        confirm({
                          header: 'Process OCR?',
                          message:
                            'This will run OCR and create an OCR guess. You will still review the fields before transaction creation.',
                          confirmText: 'Process OCR',
                          cancelText: 'Cancel',
                          onConfirm: () =>
                            runReceiptAction(
                              `/process-receipt/${receiptId}`,
                              'OCR Processing'
                            )
                        })
                      }
                      disabled={!!processingAction || isLocked}
                    >
                      {processingAction === 'OCR Processing'
                        ? 'Processing OCR...'
                        : 'Process OCR'}
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="6">
                    <IonButton
                      expand="block"
                      onClick={() =>
                        confirm({
                          header: 'Analyze Receipt?',
                          message:
                            'This will refresh the OCR guess from extracted text. You will approve reviewed fields separately.',
                          confirmText: 'Analyze Receipt',
                          cancelText: 'Cancel',
                          onConfirm: () =>
                            runReceiptAction(
                              `/analyze-receipt/${receiptId}`,
                              'Receipt Analysis'
                            )
                        })
                      }
                      disabled={!!processingAction || isLocked}
                    >
                      {processingAction === 'Receipt Analysis'
                        ? 'Analyzing...'
                        : 'Analyze Receipt'}
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="6">
                    <IonButton
                      expand="block"
                      color="success"
                      onClick={() =>
                        confirm({
                          header: 'Match Transaction?',
                          message:
                            'This will try to match this receipt to an existing transaction.',
                          confirmText: 'Match Transaction',
                          cancelText: 'Cancel',
                          onConfirm: () =>
                            runReceiptAction(
                              `/match-receipt/${receiptId}`,
                              'Transaction Matching'
                            )
                        })
                      }
                      disabled={!!processingAction || isLocked}
                    >
                      {processingAction === 'Transaction Matching'
                        ? 'Matching...'
                        : 'Match Transaction'}
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="6">
                    <IonButton
                      expand="block"
                      color="warning"
                      onClick={() =>
                        confirm({
                          header: 'Create Transaction From Approved Data?',
                          message:
                            'This will create a transaction using the reviewed merchant, amount, and date — not the raw OCR guess.',
                          confirmText: 'Create Transaction',
                          cancelText: 'Cancel',
                          onConfirm: () =>
                            runReceiptAction(
                              `/create-transaction-from-receipt/${receiptId}`,
                              'Transaction Creation'
                            )
                        })
                      }
                      disabled={!!processingAction || isLocked || !isReviewed}
                    >
                      {processingAction === 'Transaction Creation'
                        ? 'Creating...'
                        : 'Create Transaction From Approved Data'}
                    </IonButton>
                  </IonCol>
                </IonRow>
              </IonGrid>

              {!isReviewed && (
                <IonText color="warning">
                  <p>
                    Review and approve the extracted fields before creating a transaction.
                  </p>
                </IonText>
              )}

              {isLocked && (
                <IonText color="success">
                  <p>
                    This receipt is locked/linked and cannot create duplicate transactions.
                  </p>
                </IonText>
              )}
            </IonCardContent>
          </IonCard>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>OCR Guess vs Approved Receipt Data</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <IonGrid>
                <IonRow>
                  <IonCol size="12" sizeMd="6">
                    <h3>OCR Guess</h3>

                    <p>
                      <strong>Merchant:</strong>{' '}
                      {receipt.receipt_merchant_name || 'Not Detected'}
                    </p>

                    <p>
                      <strong>Amount:</strong>{' '}
                      {receipt.receipt_amount !== null &&
                      receipt.receipt_amount !== undefined
                        ? formatCurrency(receipt.receipt_amount)
                        : 'Not Detected'}
                    </p>

                    <p>
                      <strong>Date:</strong>{' '}
                      {receipt.receipt_date
                        ? formatDate(receipt.receipt_date)
                        : 'Not Detected'}
                    </p>

                    <p><strong>OCR Confidence:</strong></p>

                    <IonChip
                      color={
                        receipt.ocr_confidence >= 90
                          ? 'success'
                          : receipt.ocr_confidence >= 70
                            ? 'warning'
                            : 'danger'
                      }
                    >
                      {receipt.ocr_confidence || receipt.extraction_confidence || 0}%
                    </IonChip>
                  </IonCol>

                  <IonCol size="12" sizeMd="6">
                    <h3>User Approved</h3>

                    <IonInput
                      label="Reviewed Merchant"
                      labelPlacement="stacked"
                      value={reviewedMerchantName}
                      disabled={isLocked}
                      onIonInput={(e) =>
                        setReviewedMerchantName(e.detail.value || '')
                      }
                    />

                    <IonInput
                      label="Reviewed Amount"
                      labelPlacement="stacked"
                      type="number"
                      value={reviewedAmount}
                      disabled={isLocked}
                      onIonInput={(e) =>
                        setReviewedAmount(e.detail.value || '')
                      }
                    />

                    <IonInput
                      label="Reviewed Date"
                      labelPlacement="stacked"
                      type="date"
                      value={reviewedDate}
                      disabled={isLocked}
                      onIonInput={(e) =>
                        setReviewedDate(e.detail.value || '')
                      }
                    />

                    <br />

                    <IonButton
                      expand="block"
                      color="success"
                      onClick={saveReviewedFields}
                      disabled={!!processingAction || isLocked}
                    >
                      {processingAction === 'Save Review'
                        ? 'Saving Review...'
                        : isReviewed
                          ? 'Update Approved Receipt Data'
                          : 'Approve Reviewed Receipt Data'}
                    </IonButton>

                    <p>
                      <strong>Reviewed By User:</strong>{' '}
                      <IonChip color={isReviewed ? 'success' : 'warning'}>
                        {isReviewed ? 'Yes' : 'No'}
                      </IonChip>
                    </p>

                    <p>
                      <strong>Review Status:</strong>{' '}
                      {receipt.review_status || 'Needs Review'}
                    </p>
                  </IonCol>
                </IonRow>
              </IonGrid>
            </IonCardContent>
          </IonCard>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Receipt Status</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <IonGrid>
                <IonRow>
                  <IonCol size="12" sizeMd="6">
                    <p><strong>Receipt ID:</strong> {receipt.receipt_id}</p>
                    <p><strong>File:</strong> {receipt.file_path}</p>
                    <p>
                      <strong>Transaction ID:</strong>{' '}
                      {receipt.transaction_id || 'Not Linked'}
                    </p>
                    <p>
                      <strong>Receipt Locked:</strong>{' '}
                      {receipt.receipt_locked ? 'Yes' : 'No'}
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

                    <p>
                      <strong>Auto Created:</strong>{' '}
                      {receipt.auto_created_transaction ? 'Yes' : 'No'}
                    </p>
                  </IonCol>
                </IonRow>
              </IonGrid>
            </IonCardContent>
          </IonCard>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Linked / Matched Transaction</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <IonGrid>
                <IonRow>
                  <IonCol size="12" sizeMd="6">
                    <p>
                      <strong>Transaction Merchant:</strong>{' '}
                      {receipt.transaction_merchant_name || 'Not Linked'}
                    </p>

                    <p>
                      <strong>Transaction Date:</strong>{' '}
                      {receipt.transaction_date
                        ? formatDate(receipt.transaction_date)
                        : 'Not Linked'}
                    </p>

                    <p>
                      <strong>Transaction Amount:</strong>{' '}
                      {receipt.transaction_amount !== null &&
                      receipt.transaction_amount !== undefined
                        ? formatCurrency(receipt.transaction_amount)
                        : 'Not Linked'}
                    </p>
                  </IonCol>

                  <IonCol size="12" sizeMd="6">
                    <p><strong>Matched Transaction ID:</strong></p>
                    <p>{receipt.matched_transaction_id || 'Not Matched'}</p>

                    <p><strong>Match Confidence:</strong></p>

                    <IonChip
                      color={
                        receipt.match_confidence >= 80
                          ? 'success'
                          : receipt.match_confidence >= 50
                            ? 'warning'
                            : 'medium'
                      }
                    >
                      {receipt.match_confidence || 0}%
                    </IonChip>
                  </IonCol>
                </IonRow>
              </IonGrid>
            </IonCardContent>
          </IonCard>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Extracted OCR Text</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <pre style={{ whiteSpace: 'pre-wrap' }}>
                {receipt.extracted_text || 'No OCR text has been extracted yet.'}
              </pre>
            </IonCardContent>
          </IonCard>
        </>
      )}
    </AppShell>
  );
};

export default ReceiptDetail;
