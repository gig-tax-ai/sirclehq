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
  ArcElement,
  Tooltip,
  Legend
} from 'chart.js';

import { Pie } from 'react-chartjs-2';

ChartJS.register(
  ArcElement,
  Tooltip,
  Legend
);

const ExpenseChart: React.FC = () => {

  const [chartData, setChartData] = useState<any>(null);

  const loadChart = async () => {

    const token =
      localStorage.getItem('token');

    const response = await fetch(
      'http://127.0.0.1:8000/expense-summary',
      {
        headers: {
          Authorization: `Bearer ${token}`
        }
      }
    );

    const data = await response.json();

    const labels =
      data.expense_summary.map(
        (item: any) => item.category_name
      );

    const values =
      data.expense_summary.map(
        (item: any) => item.total_amount
      );

    setChartData({
      labels,
      datasets: [
        {
          data: values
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
            Expense Breakdown
          </IonTitle>
        </IonToolbar>
      </IonHeader>

      <IonContent className="ion-padding">

        <IonButton
          expand="block"
          routerLink="/dashboard"
        >
          Back to Dashboard
        </IonButton>

        {chartData && (
          <Pie data={chartData} />
        )}

      </IonContent>

    </IonPage>
  );
};

export default ExpenseChart;