import { useEffect, useState } from 'react';
import { formatCurrency } from '../utils/formatters';
import { apiFetch } from '../services/api';
import AppShell from '../components/AppShell';

import {
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonGrid,
  IonRow,
  IonCol,
  IonText,
  IonSpinner,
  IonButton
} from '@ionic/react';

import {
  Chart as ChartJS,
  ArcElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Tooltip,
  Legend
} from 'chart.js';

import { Pie, Line, Bar } from 'react-chartjs-2';

ChartJS.register(
  ArcElement,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  BarElement,
  Tooltip,
  Legend
);

const Dashboard: React.FC = () => {
  const [dashboard, setDashboard] = useState<any>(null);
  const [expenseChart, setExpenseChart] = useState<any>(null);
  const [incomeChart, setIncomeChart] = useState<any>(null);
  const [profitChart, setProfitChart] = useState<any>(null);
  const [message, setMessage] = useState('');
  const [loading, setLoading] = useState(true);

  const loadDashboardData = async () => {
    try {
      setLoading(true);
      setMessage('');

      const dashboardData = await apiFetch('/dashboard');
      const expenseData = await apiFetch('/expense-summary');
      const incomeData = await apiFetch('/income-trends');
      const profitData = await apiFetch('/monthly-summary');

      setDashboard(dashboardData);

      setExpenseChart({
        labels: expenseData.expense_summary.map(
          (item: any) => item.category_name || 'Uncategorized'
        ),
        datasets: [
          {
            data: expenseData.expense_summary.map(
              (item: any) => item.total_amount
            )
          }
        ]
      });

      setIncomeChart({
        labels: incomeData.income_trends.map((item: any) => item.month),
        datasets: [
          {
            label: 'Income',
            data: incomeData.income_trends.map((item: any) => item.income)
          }
        ]
      });

      setProfitChart({
        labels: profitData.monthly_summary.map((item: any) => item.month),
        datasets: [
          {
            label: 'Income',
            data: profitData.monthly_summary.map((item: any) => item.income)
          },
          {
            label: 'Expenses',
            data: profitData.monthly_summary.map((item: any) => item.expenses)
          },
          {
            label: 'Net Income',
            data: profitData.monthly_summary.map((item: any) => item.net_income)
          }
        ]
      });
    } catch (error: any) {
      setMessage(error.message || 'Could not load dashboard.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboardData();
  }, []);

  return (
    <AppShell title="AI Tax Strategy Dashboard">
      {loading && (
        <div style={{ textAlign: 'center', marginTop: '60px' }}>
          <IonSpinner />
          <p>Loading financial intelligence...</p>
        </div>
      )}

      {message && (
        <IonText color="danger">
          <p>{message}</p>
        </IonText>
      )}

      {!loading && dashboard && (
        <>
          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeMd="3">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Total Income</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(dashboard.total_income)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="3">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Total Expenses</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(dashboard.total_expenses)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="3">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Net Income</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{formatCurrency(dashboard.net_income)}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeMd="3">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Transactions</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    <h1>{dashboard.transaction_count}</h1>
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>
          </IonGrid>

          <IonGrid>
            <IonRow>
              <IonCol size="12" sizeLg="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Expense Breakdown</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    {expenseChart ? <Pie data={expenseChart} /> : 'No expense data yet.'}
                  </IonCardContent>
                </IonCard>
              </IonCol>

              <IonCol size="12" sizeLg="6">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Income Trend</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    {incomeChart ? <Line data={incomeChart} /> : 'No income data yet.'}
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>

            <IonRow>
              <IonCol size="12">
                <IonCard>
                  <IonCardHeader>
                    <IonCardTitle>Monthly Profitability</IonCardTitle>
                  </IonCardHeader>
                  <IonCardContent>
                    {profitChart ? <Bar data={profitChart} /> : 'No monthly data yet.'}
                  </IonCardContent>
                </IonCard>
              </IonCol>
            </IonRow>
          </IonGrid>

          <IonCard>
            <IonCardHeader>
              <IonCardTitle>Fast Actions</IonCardTitle>
            </IonCardHeader>

            <IonCardContent>
              <IonGrid>
                <IonRow>
                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" routerLink="/transactions">
                      Add / View Transactions
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" routerLink="/receipt-upload">
                      Upload Receipt
                    </IonButton>
                  </IonCol>

                  <IonCol size="12" sizeMd="4">
                    <IonButton expand="block" routerLink="/tax-recommendations">
                      AI Tax Advisor
                    </IonButton>
                  </IonCol>
                </IonRow>
              </IonGrid>
            </IonCardContent>
          </IonCard>
        </>
      )}
    </AppShell>
  );
};

export default Dashboard;