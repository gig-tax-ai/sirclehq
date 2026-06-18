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

const TaxEstimate: React.FC = () => {
  const [taxData, setTaxData] = useState<any>(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const loadTaxEstimate = async () => {
    try {
      setLoading(true);
      setMessage('');

      const data = await apiFetch('/tax-estimate');

      setTaxData(data);
    } catch (error: any) {
      setMessage(error.message || 'Could not load tax estimate.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTaxEstimate();
  }, []);

  const netIncome = Number(taxData?.net_income || 0);
  const estimatedTotalTax = Number(taxData?.estimated_total_tax || 0);
  const effectiveRate =
    netIncome > 0 ? (estimatedTotalTax / netIncome) * 100 : 0;

  return (
    <AppShell title="Tax Estimate">
      {loading && (
        <div style={{ textAlign: 'center', marginTop: '40px' }}>
          <IonSpinner />
          <p>Calculating tax estimate...</p>
        </div>
      )}

      {message && (
        <IonText color="danger">
          <p>{message}</p>
        </IonText>
      )}

      {!loading && taxData && (
        <>
          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeMd="4">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Total Income</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(taxData.total_income)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="4">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Total Expenses</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(taxData.total_expenses)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="4">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Net Income</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(taxData.net_income)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>
          </IonGrid>

          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeMd="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Estimated Total Tax</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(taxData.estimated_total_tax)}</h1>
                    <IonChip color="warning">
                      Effective Rate: {effectiveRate.toFixed(1)}%
                    </IonChip>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Estimated Quarterly Payment</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(taxData.estimated_quarterly_payment)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>

            <IonRow>
              <IonCol size="12" sizeMd="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Self Employment Tax</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h2>{formatCurrency(taxData.self_employment_tax)}</h2>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Federal Tax Estimate</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h2>{formatCurrency(taxData.estimated_federal_tax)}</h2>
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>
          </IonGrid>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Tax Strategy Actions</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <IonGrid>
                <IonRow>
                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" routerLink="/tax-recommendations">
                      Open AI Tax Advisor
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" routerLink="/expense-summary">
                      Review Expenses
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" routerLink="/transactions">
                      Review Transactions
                    </IonButton>
                  </IonCol>
                </IonRow>
              </IonGrid>
            </IonCardContent>
          </IonCard>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Disclaimer</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              {taxData.disclaimer}
            </IonCardContent>
          </IonCard>
        </>
      )}

      {!loading && !taxData && (
        <IonCard>
          <IonCardHeader>
            <IonCardTitle>No Tax Data Yet</IonCardTitle>
          </IonCardHeader>

          <IonCardContent>
            Add income and expense transactions to generate a tax estimate.
          </IonCardContent>
        </IonCard>
      )}
    </AppShell>
  );
};

export default TaxEstimate;