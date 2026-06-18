import { useEffect, useState } from 'react';

import {
  IonPage,
  IonHeader,
  IonToolbar,
  IonTitle,
  IonContent,
  IonButton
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

const MonthlyProfitChart: React.FC = () => {
  const [chartData, setChartData] = useState<any>(null);

  const loadChart = async () => {
    const token = localStorage.getItem('token');

    const response = await fetch(
      'http://127.0.0.1:8000/monthly-summary',
      {
        headers: {
          Authorization: `Bearer ${token}`
        }
      }
    );

    const data = await response.json();

    const labels = data.monthly_summary.map(
      (item: any) => item.month
    );

    const income = data.monthly_summary.map(
      (item: any) => item.income
    );

    const expenses = data.monthly_summary.map(
      (item: any) => item.expenses
    );

    const netIncome = data.monthly_summary.map(
      (item: any) => item.net_income
    );

    setChartData({
      labels,
      datasets: [
        {
          label: 'Income',
          data: income
        },
        {
          label: 'Expenses',
          data: expenses
        },
        {
          label: 'Net Income',
          data: netIncome
        }
      ]
    });
  };

  useEffect(() => {
    loadChart();
  }, []);

  return (
    <IonPage>
      <IonHeader>
        <IonToolbar>
          <IonTitle>
            Monthly Profitability
          </IonTitle>
        </IonToolbar>
      </IonHeader>

      <IonContent className="ion-padding">
        <IonButton expand="block" routerLink="/dashboard">
          Back to Dashboard
        </IonButton>

        {chartData && (
          <Bar data={chartData} />
        )}
      </IonContent>
    </IonPage>
  );
};

export default MonthlyProfitChart;