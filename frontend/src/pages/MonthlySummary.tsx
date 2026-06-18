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
  BarElement,
  Tooltip,
  Legend
} from 'chart.js';

import { Bar } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  BarElement,
  Tooltip,
  Legend
);

const MonthlySummary: React.FC = () => {
  const [summary, setSummary] = useState<any[]>([]);
  const [chartData, setChartData] = useState<any>(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const loadSummary = async () => {
    try {
      setLoading(true);

      const data = await apiFetch('/monthly-summary');

      const monthlyData = data.monthly_summary || [];

      setSummary(monthlyData);

      setChartData({
        labels: monthlyData.map((m: any) => formatDate(m.month)),
        datasets: [
          {
            label: 'Income',
            data: monthlyData.map((m: any) => m.income)
          },
          {
            label: 'Expenses',
            data: monthlyData.map((m: any) => m.expenses)
          },
          {
            label: 'Net Income',
            data: monthlyData.map((m: any) => m.net_income)
          }
        ]
      });
    } catch (error: any) {
      setMessage(error.message || 'Could not load monthly summary.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSummary();
  }, []);

  return (
    <AppShell title="Monthly Summary">
      {loading && (
        <div style={{ textAlign: 'center', marginTop: '40px' }}>
          <IonSpinner />
          <p>Loading monthly summary...</p>
        </div>
      )}

      {message && (
        <IonText color="danger">
          <p>{message}</p>
        </IonText>
      )}

      {!loading && (
        <>
          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Monthly Performance</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              {chartData && <Bar data={chartData} />}
            </IonCardContent>
          </IonCard>

          <IonButton
            expand="block"
            onClick={loadSummary}
          >
            Refresh Monthly Summary
          </IonButton>

          {summary.map((month, index) => (
            <IonCard key={index}>
              <IonCardHeader>
                <IonCardTitle>
                  {formatDate(month.month)}
                </IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <IonGrid>
                  <IonRow>
                    <IonCol size="12" sizeMd="4">
                      <p>
                        <strong>Income</strong>
                      </p>
                      <h2>{formatCurrency(month.income)}</h2>
                    </IonCol>

                    <IonCol size="12" sizeMd="4">
                      <p>
                        <strong>Expenses</strong>
                      </p>
                      <h2>{formatCurrency(month.expenses)}</h2>
                    </IonCol>

                    <IonCol size="12" sizeMd="4">
                      <p>
                        <strong>Net Income</strong>
                      </p>

                      <IonChip
                        color={
                          Number(month.net_income) >= 0
                            ? 'success'
                            : 'danger'
                        }
                      >
                        {formatCurrency(month.net_income)}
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

export default MonthlySummary;