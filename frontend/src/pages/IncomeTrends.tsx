import { useEffect, useState } from 'react';

import AppShell from '../components/AppShell';
import { apiFetch } from '../services/api';
import { formatCurrency, formatDate } from '../utils/formatters';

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

import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend
} from 'chart.js';

import { Line } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Tooltip,
  Legend
);

const IncomeTrends: React.FC = () => {
  const [trends, setTrends] = useState<any[]>([]);
  const [chartData, setChartData] = useState<any>(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const loadTrends = async () => {
    try {
      setLoading(true);
      setMessage('');

      const data = await apiFetch('/income-trends');
      const incomeTrends = data.income_trends || [];

      setTrends(incomeTrends);

      setChartData({
        labels: incomeTrends.map((item: any) => formatDate(item.month)),
        datasets: [
          {
            label: 'Income',
            data: incomeTrends.map((item: any) => item.income)
          }
        ]
      });
    } catch (error: any) {
      setMessage(error.message || 'Could not load income trends.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadTrends();
  }, []);

  const totalIncome = trends.reduce(
    (sum, item) => sum + Number(item.income || 0),
    0
  );

  const averageIncome =
    trends.length > 0 ? totalIncome / trends.length : 0;

  const latestIncome =
    trends.length > 0
      ? Number(trends[trends.length - 1].income || 0)
      : 0;

  return (
    <AppShell title="Income Trends">
      {loading && (
        <div style={{ textAlign: 'center', marginTop: '40px' }}>
          <IonSpinner />
          <p>Loading income trends...</p>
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
              <IonCol size="12" sizeMd="4">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Total Income</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(totalIncome)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="4">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Average Monthly Income</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(averageIncome)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="4">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Latest Month</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(latestIncome)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>
          </IonGrid>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Income Trend Chart</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              {chartData ? (
                <Line data={chartData} />
              ) : (
                <p>No chart data available.</p>
              )}
            </IonCardContent>
          </IonCard>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Income Actions</IonCardTitle>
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
                    <IonButton expand="block" routerLink="/monthly-summary">
                      Monthly Summary
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" onClick={loadTrends}>
                      Refresh Trends
                    </IonButton>
                  </IonCol>
                </IonRow>
              </IonGrid>
            </IonCardContent>
          </IonCard>

          {trends.length === 0 && (
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>No Income Trends Yet</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                Add income transactions to generate monthly income trends.
              </IonCardContent>
            </IonCard>
          )}

          {trends.map((trend, index) => (
            <IonCard key={index}>
              <IonCardHeader>
                <IonCardTitle>
                  {formatDate(trend.month)}
                </IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <IonGrid>
                  <IonRow>
                    <IonCol size="12" sizeMd="6">
                      <h2>{formatCurrency(trend.income)}</h2>
                    </IonCol>

                    <IonCol size="12" sizeMd="6">
                      <IonChip color="success">
                        Income Month
                      </IonChip>
                    </IonCol>
                  </IonRow>
                </IonGrid>
              </IonCardContent>
            </IonCard>
          ))}
        </>
      )}
    </AppShell>
  );
};

export default IncomeTrends;