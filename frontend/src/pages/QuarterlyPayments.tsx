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

const QuarterlyPayments: React.FC = () => {
  const [payments, setPayments] = useState<any>(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const loadPayments = async () => {
    try {
      setLoading(true);

      const data = await apiFetch('/quarterly-payments');

      setPayments(data);
    } catch (error: any) {
      setMessage(
        error.message || 'Could not load quarterly payments.'
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadPayments();
  }, []);

  return (
    <AppShell title="Quarterly Payments">
      {loading && (
        <div style={{ textAlign: 'center', marginTop: '40px' }}>
          <IonSpinner />
          <p>Calculating quarterly payments...</p>
        </div>
      )}

      {message && (
        <IonText color="danger">
          <p>{message}</p>
        </IonText>
      )}

      {!loading && payments && (
        <>
          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeMd="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>
                      Annual Estimated Tax
                    </IonCardTitle>
                  </IonCardHeader>

                  <IonCardContent>
                    <h1>
                      {formatCurrency(
                        payments.estimated_total_tax
                      )}
                    </h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>
                      Quarterly Payment
                    </IonCardTitle>
                  </IonCardHeader>

                  <IonCardContent>
                    <h1>
                      {formatCurrency(
                        payments.estimated_quarterly_payment
                      )}
                    </h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>
          </IonGrid>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>
                Quarterly Schedule
              </IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <IonGrid>
                <IonRow>
                  <IonCol><IonChip>Q1</IonChip></IonCol>
                  <IonCol>
                    {formatCurrency(
                      payments.estimated_quarterly_payment
                    )}
                  </IonCol>
                </IonRow>

                <IonRow>
                  <IonCol><IonChip>Q2</IonChip></IonCol>
                  <IonCol>
                    {formatCurrency(
                      payments.estimated_quarterly_payment
                    )}
                  </IonCol>
                </IonRow>

                <IonRow>
                  <IonCol><IonChip>Q3</IonChip></IonCol>
                  <IonCol>
                    {formatCurrency(
                      payments.estimated_quarterly_payment
                    )}
                  </IonCol>
                </IonRow>

                <IonRow>
                  <IonCol><IonChip>Q4</IonChip></IonCol>
                  <IonCol>
                    {formatCurrency(
                      payments.estimated_quarterly_payment
                    )}
                  </IonCol>
                </IonRow>
              </IonGrid>
            </IonCardContent>
          </IonCard>

          <IonButton
            expand="block"
            routerLink="/tax-estimate"
          >
            View Full Tax Estimate
          </IonButton>

          <IonButton
            expand="block"
            routerLink="/tax-recommendations"
          >
            Open AI Tax Advisor
          </IonButton>
        </>
      )}
    </AppShell>
  );
};

export default QuarterlyPayments;