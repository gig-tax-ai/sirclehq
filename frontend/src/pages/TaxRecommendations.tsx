import { useEffect, useState } from 'react';

import AppShell from '../components/AppShell';
import { apiFetch } from '../services/api';
import { formatCurrency } from '../utils/formatters';

import {
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonButton,
  IonText,
  IonSpinner,
  IonGrid,
  IonRow,
  IonCol,
  IonChip
} from '@ionic/react';

const TaxRecommendations: React.FC = () => {
  const [advisorData, setAdvisorData] = useState<any>(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const loadAdvisor = async () => {
    try {
      setLoading(true);
      setMessage('');

      const data = await apiFetch('/tax-recommendations');

      setAdvisorData(data);
    } catch (error: any) {
      setMessage(error.message || 'Could not load AI Tax Advisor.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAdvisor();
  }, []);

  const deductionCount = advisorData?.deductions?.length || 0;

  const estimatedSavings = Number(
    advisorData?.estimated_tax_savings || 0
  );

  const totalDeductions = Number(
    advisorData?.total_potential_deductions || 0
  );

  const riskLevel =
    deductionCount >= 5
      ? 'Low'
      : deductionCount >= 2
        ? 'Medium'
        : 'Needs Review';

  const riskColor =
    riskLevel === 'Low'
      ? 'success'
      : riskLevel === 'Medium'
        ? 'warning'
        : 'danger';

  return (
    <AppShell title="AI Tax Advisor">
      {loading && (
        <div style={{ textAlign: 'center', marginTop: '40px' }}>
          <IonSpinner />
          <p>Analyzing tax opportunities...</p>
        </div>
      )}

      {message && (
        <IonText color="danger">
          <p>{message}</p>
        </IonText>
      )}

      {!loading && advisorData && (
        <>
          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeMd="4">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Potential Deductions</IonCardTitle>
                  </IonCardHeader>

                  <IonCardContent>
                    <h1>{formatCurrency(totalDeductions)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="4">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Estimated Tax Savings</IonCardTitle>
                  </IonCardHeader>

                  <IonCardContent>
                    <h1>{formatCurrency(estimatedSavings)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="4">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Tax Profile Status</IonCardTitle>
                  </IonCardHeader>

                  <IonCardContent>
                    <IonChip color={riskColor}>
                      {riskLevel}
                    </IonChip>

                    <p>
                      {deductionCount} deductible categories detected.
                    </p>
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>
          </IonGrid>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Advisor Summary</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <p>
                The AI Tax Advisor reviewed your categorized business expenses
                and identified deduction opportunities based on your current
                transaction data.
              </p>

              <p>
                {advisorData.message}
              </p>
            </IonCardContent>
          </IonCard>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Recommended Actions</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <IonGrid>
                <IonRow>
                  <IonCol size="12" sizeMd="6">
                    <IonButton expand="block" routerLink="/transactions">
                      Review Transactions
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="6">
                    <IonButton expand="block" routerLink="/receipts">
                      Review Receipts
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="6">
                    <IonButton expand="block" routerLink="/receipt-upload">
                      Upload More Receipts
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="6">
                    <IonButton expand="block" routerLink="/mileage">
                      Review Mileage
                    </IonButton>
                  </IonCol>
                </IonRow>
              </IonGrid>
            </IonCardContent>
          </IonCard>

          {deductionCount === 0 && (
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>No Deduction Opportunities Yet</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                Add transactions, upload receipts, and run AI Categorize All to
                start generating deduction recommendations.
              </IonCardContent>
            </IonCard>
          )}

          {deductionCount > 0 && (
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>Deduction Opportunities</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                {advisorData.deductions.map(
                  (deduction: any, index: number) => (
                    <IonCard key={index}>
                      <IonCardHeader>
                        <IonCardTitle>
                          {deduction.category}
                        </IonCardTitle>
                      </IonCardHeader>

                      <IonCardContent>
                        <h2>
                          {formatCurrency(deduction.amount)}
                        </h2>

                        <p>
                          {deduction.recommendation}
                        </p>
                      </IonCardContent>
                    </IonCard>
                  )
                )}
              </IonCardContent>
            </IonCard>
          )}
        </>
      )}
    </AppShell>
  );
};

export default TaxRecommendations;