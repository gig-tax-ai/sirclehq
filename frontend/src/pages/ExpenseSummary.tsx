import { useEffect, useState } from 'react';

import AppShell from '../components/AppShell';
import { apiFetch } from '../services/api';
import { formatCurrency } from '../utils/formatters';

import {
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonText,
  IonSpinner,
  IonGrid,
  IonRow,
  IonCol,
  IonButton,
  IonChip
} from '@ionic/react';

const ExpenseSummary: React.FC = () => {
  const [summary, setSummary] = useState<any[]>([]);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const loadSummary = async () => {
    try {
      setLoading(true);
      setMessage('');

      const data = await apiFetch('/expense-summary');

      setSummary(data.expense_summary || []);
    } catch (error: any) {
      setMessage(error.message || 'Could not load expense summary.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSummary();
  }, []);

  const totalExpenses = summary.reduce(
    (sum, item) => sum + Number(item.total_amount || 0),
    0
  );

  return (
    <AppShell title="Expense Summary">
      {loading && (
        <div style={{ textAlign: 'center', marginTop: '40px' }}>
          <IonSpinner />
          <p>Loading expense summary...</p>
        </div>
      )}

      {message && (
        <IonText color="danger">
          <p>{message}</p>
        </IonText>
      )}

      {!loading && (
        <>
          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeMd="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Total Expenses</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(totalExpenses)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Categories</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{summary.length}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>
          </IonGrid>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Expense Actions</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <IonGrid>
                <IonRow>
                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" routerLink="/transactions">
                      Review Transactions
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" routerLink="/expense-chart">
                      View Expense Chart
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" onClick={loadSummary}>
                      Refresh Summary
                    </IonButton>
                  </IonCol>
                </IonRow>
              </IonGrid>
            </IonCardContent>
          </IonCard>

          {summary.length === 0 && (
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>No Expenses Yet</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                Add or upload expense transactions to see category breakdowns.
              </IonCardContent>
            </IonCard>
          )}

          {summary.map((item, index) => {
            const amount = Number(item.total_amount || 0);
            const percentage =
              totalExpenses > 0
                ? (amount / totalExpenses) * 100
                : 0;

            return (
              <IonCard key={index}>
                <IonCardHeader>
                  <IonCardTitle>
                    {item.category_name || 'Uncategorized'}
                  </IonCardTitle>
                </IonCardHeader>

                <IonCardContent>
                  <IonGrid>
                    <IonRow>
                      <IonCol size="12" sizeMd="6">
                        <h2>{formatCurrency(amount)}</h2>
                      </IonCol>

                      <IonCol size="12" sizeMd="6">
                        <IonChip color="primary">
                          {percentage.toFixed(1)}% of expenses
                        </IonChip>
                      </IonCol>
                    </IonRow>
                  </IonGrid>
                </IonCardContent>
              </IonCard>
            );
          })}
        </>
      )}
    </AppShell>
  );
};

export default ExpenseSummary;