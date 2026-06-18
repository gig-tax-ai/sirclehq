import { useEffect, useState } from 'react';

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
  IonInput,
  IonSelect,
  IonSelectOption,
  IonGrid,
  IonRow,
  IonCol,
  IonChip
} from '@ionic/react';

const Transactions: React.FC = () => {
  const [transactions, setTransactions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [showForm, setShowForm] = useState(false);

  const [transactionDate, setTransactionDate] = useState('');
  const [merchantName, setMerchantName] = useState('');
  const [description, setDescription] = useState('');
  const [amount, setAmount] = useState('');
  const [transactionType, setTransactionType] = useState('expense');
  const [categoryId, setCategoryId] = useState('17');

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

  const loadTransactions = async () => {
    try {
      setLoading(true);
      const data = await apiFetch('/transactions');
      setTransactions(data.transactions || []);
    } catch (error: any) {
      showError(error.message || 'Could not load transactions.');
    } finally {
      setLoading(false);
    }
  };

  const resetForm = () => {
    setTransactionDate('');
    setMerchantName('');
    setDescription('');
    setAmount('');
    setTransactionType('expense');
    setCategoryId('17');
  };

  const validateForm = () => {
    if (!transactionDate) return 'Transaction date is required.';
    if (!merchantName.trim()) return 'Merchant name is required.';
    if (!amount || Number(amount) <= 0) return 'Amount must be greater than 0.';
    if (!transactionType) return 'Transaction type is required.';
    if (!categoryId) return 'Category is required.';

    return '';
  };

  const addTransaction = async () => {
    const validationError = validateForm();

    if (validationError) {
      showError(validationError);
      return;
    }

    try {
      setSaving(true);

      const data = await apiFetch('/transactions', {
        method: 'POST',
        body: JSON.stringify({
          transaction_date: transactionDate,
          merchant_name: merchantName,
          description,
          amount: parseFloat(amount),
          transaction_type: transactionType,
          category_id: parseInt(categoryId),
          is_business: true
        })
      });

      showSuccess(data.message || 'Transaction added successfully.');

      setShowForm(false);
      resetForm();

      await loadTransactions();
    } catch (error: any) {
      showError(error.message || 'Could not add transaction.');
    } finally {
      setSaving(false);
    }
  };

  const categorizeTransaction = async (transactionId: string) => {
    try {
      const data = await apiFetch('/categorize-transaction', {
        method: 'POST',
        body: JSON.stringify({
          transaction_id: transactionId
        })
      });

      showSuccess(
        data.confidence
          ? `${data.message}. Confidence: ${data.confidence}%`
          : data.message
      );

      await loadTransactions();
    } catch (error: any) {
      showError(error.message || 'Categorization failed.');
    }
  };

  const categorizeAllTransactions = async () => {
    try {
      setLoading(true);

      const data = await apiFetch('/categorize-all-transactions', {
        method: 'POST'
      });

      showSuccess(
        `Processed: ${data.processed}, Categorized: ${data.categorized}, Unmatched: ${data.unmatched}`
      );

      await loadTransactions();
    } catch (error: any) {
      showError(error.message || 'Could not categorize transactions.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTransactions();
  }, []);

  return (
    <AppShell
      title="Transactions"
      loading={loading}
      loadingMessage="Loading transactions..."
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

      <IonCard>
        <IonCardHeader>
          <IonCardTitle>Transaction Controls</IonCardTitle>
        </IonCardHeader>

        <IonCardContent>
          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeMd="6">
                <IonButton
                  expand="block"
                  onClick={() => setShowForm(!showForm)}
                >
                  {showForm ? 'Hide Add Form' : '+ Add Transaction'}
                </IonButton>
              </IonCol>

              <IonCol size="12" sizeMd="6">
                <IonButton
                  expand="block"
                  color="success"
                  onClick={() =>
                    confirm({
                      header: 'AI Categorize All?',
                      message:
                        'This will process every uncategorized transaction for your account.',
                      confirmText: 'Run AI Categorization',
                      cancelText: 'Cancel',
                      onConfirm: categorizeAllTransactions
                    })
                  }
                >
                  AI Categorize All
                </IonButton>
              </IonCol>
            </IonRow>
          </IonGrid>
        </IonCardContent>
      </IonCard>

      {showForm && (
        <IonCard>
          <IonCardHeader>
            <IonCardTitle>Add Transaction</IonCardTitle>
          </IonCardHeader>

          <IonCardContent>
            <IonInput
              label="Transaction Date"
              labelPlacement="stacked"
              type="date"
              value={transactionDate}
              onIonInput={(e) => setTransactionDate(e.detail.value!)}
            />

            <IonInput
              label="Merchant Name"
              labelPlacement="stacked"
              placeholder="Shell, Uber Eats, Microsoft"
              value={merchantName}
              onIonInput={(e) => setMerchantName(e.detail.value!)}
            />

            <IonInput
              label="Description"
              labelPlacement="stacked"
              placeholder="Fuel purchase, weekly payout, software"
              value={description}
              onIonInput={(e) => setDescription(e.detail.value!)}
            />

            <IonInput
              label="Amount"
              labelPlacement="stacked"
              type="number"
              placeholder="0.00"
              value={amount}
              onIonInput={(e) => setAmount(e.detail.value!)}
            />

            <IonSelect
              label="Transaction Type"
              labelPlacement="stacked"
              value={transactionType}
              onIonChange={(e) => setTransactionType(e.detail.value)}
            >
              <IonSelectOption value="expense">Expense</IonSelectOption>
              <IonSelectOption value="income">Income</IonSelectOption>
            </IonSelect>

            <IonSelect
              label="Category"
              labelPlacement="stacked"
              value={categoryId}
              onIonChange={(e) => setCategoryId(e.detail.value)}
            >
              <IonSelectOption value="3">Fuel</IonSelectOption>
              <IonSelectOption value="5">Phone and Internet</IonSelectOption>
              <IonSelectOption value="6">Supplies</IonSelectOption>
              <IonSelectOption value="7">Meals</IonSelectOption>
              <IonSelectOption value="8">Advertising</IonSelectOption>
              <IonSelectOption value="9">
                Software and Subscriptions
              </IonSelectOption>
              <IonSelectOption value="11">Parking and Tolls</IonSelectOption>
              <IonSelectOption value="17">Uncategorized</IonSelectOption>
            </IonSelect>

            <br />

            <IonButton
              expand="block"
              onClick={addTransaction}
              disabled={saving}
            >
              {saving ? 'Saving...' : 'Save Transaction'}
            </IonButton>
          </IonCardContent>
        </IonCard>
      )}

      {transactions.length === 0 && (
        <IonCard>
          <IonCardHeader>
            <IonCardTitle>No Transactions Yet</IonCardTitle>
          </IonCardHeader>

          <IonCardContent>
            Add a transaction manually or upload a CSV to start building your tax profile.
          </IonCardContent>
        </IonCard>
      )}

      {transactions.map((transaction) => (
        <IonCard key={transaction.transaction_id}>
          <IonCardHeader>
            <IonCardTitle>{transaction.merchant_name}</IonCardTitle>
          </IonCardHeader>

          <IonCardContent>
            <IonGrid>
              <IonRow>
                <IonCol size="12" sizeMd="6">
                  <p>
                    <strong>Date:</strong>{' '}
                    {formatDate(transaction.transaction_date)}
                  </p>

                  <p>
                    <strong>Description:</strong>{' '}
                    {transaction.description || 'N/A'}
                  </p>

                  <p>
                    <strong>Amount:</strong>{' '}
                    {formatCurrency(transaction.amount)}
                  </p>
                </IonCol>

                <IonCol size="12" sizeMd="6">
                  <p>
                    <strong>Type:</strong>{' '}
                    {transaction.transaction_type}
                  </p>

                  <p>
                    <strong>AI Categorized:</strong>
                  </p>

                  <IonChip
                    color={transaction.ai_categorized ? 'success' : 'medium'}
                  >
                    {transaction.ai_categorized ? 'Yes' : 'No'}
                  </IonChip>
                </IonCol>
              </IonRow>
            </IonGrid>

            <IonButton
              expand="block"
              onClick={() =>
                confirm({
                  header: 'AI Categorize Transaction?',
                  message: `This will categorize ${transaction.merchant_name}.`,
                  confirmText: 'Categorize',
                  cancelText: 'Cancel',
                  onConfirm: () =>
                    categorizeTransaction(transaction.transaction_id)
                })
              }
              disabled={transaction.ai_categorized}
            >
              {transaction.ai_categorized
                ? 'Already Categorized'
                : 'AI Categorize'}
            </IonButton>
          </IonCardContent>
        </IonCard>
      ))}
    </AppShell>
  );
};

export default Transactions;