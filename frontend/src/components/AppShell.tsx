import {
  IonHeader,
  IonContent,
  IonPage,
  IonGrid,
  IonRow,
  IonCol,
  IonButton,
  IonCard,
  IonCardContent,
  IonText,
  IonIcon
} from '@ionic/react';

import {
  speedometerOutline,
  cardOutline,
  carOutline,
  calculatorOutline,
  bulbOutline,
  receiptOutline,
  cloudUploadOutline,
  pieChartOutline,
  trendingUpOutline,
  calendarOutline,
  cashOutline
} from 'ionicons/icons';

import { useLocation } from 'react-router-dom';

import AppHeader from './AppHeader';
import LoadingOverlay from './LoadingOverlay';

const AppShell: React.FC<{
  title: string;
  children: React.ReactNode;
  loading?: boolean;
  loadingMessage?: string;
}> = ({
  title,
  children,
  loading = false,
  loadingMessage = 'Loading...'
}) => {
  const location = useLocation();

  const navItems = [
    {
      label: 'Dashboard',
      path: '/dashboard',
      icon: speedometerOutline
    },
    {
      label: 'Transactions',
      path: '/transactions',
      icon: cardOutline
    },
    {
      label: 'Mileage',
      path: '/mileage',
      icon: carOutline
    },
    {
      label: 'Tax Estimate',
      path: '/tax-estimate',
      icon: calculatorOutline
    },
    {
      label: 'AI Tax Advisor',
      path: '/tax-recommendations',
      icon: bulbOutline
    },
    {
      label: 'Receipts',
      path: '/receipts',
      icon: receiptOutline
    },
    {
      label: 'Upload Receipt',
      path: '/receipt-upload',
      icon: cloudUploadOutline
    },
    {
      label: 'Expense Summary',
      path: '/expense-summary',
      icon: pieChartOutline
    },
    {
      label: 'Income Trends',
      path: '/income-trends',
      icon: trendingUpOutline
    },
    {
      label: 'Monthly Summary',
      path: '/monthly-summary',
      icon: calendarOutline
    },
    {
      label: 'Quarterly Payments',
      path: '/quarterly-payments',
      icon: cashOutline
    }
  ];

  const isActive = (path: string) => {
    return location.pathname === path;
  };

  return (
    <IonPage>
      <IonHeader>
        <AppHeader title={title} />
      </IonHeader>

      <IonContent className="ion-padding">
        <IonGrid>
          <IonRow>
            <IonCol size="12" sizeLg="3">
              <IonCard>
                <IonCardContent>
                  <IonText>
                    <h2 style={{ marginTop: 0 }}>
                      Navigation
                    </h2>
                  </IonText>

                  {navItems.map((item) => (
                    <IonButton
                      key={item.path}
                      expand="block"
                      routerLink={item.path}
                      fill={isActive(item.path) ? 'solid' : 'outline'}
                      color={isActive(item.path) ? 'primary' : 'medium'}
                      style={{
                        marginBottom: '10px',
                        justifyContent: 'flex-start'
                      }}
                    >
                      <IonIcon
                        icon={item.icon}
                        slot="start"
                      />
                      {item.label}
                    </IonButton>
                  ))}
                </IonCardContent>
              </IonCard>
            </IonCol>

            <IonCol size="12" sizeLg="9">
              {loading ? (
                <LoadingOverlay message={loadingMessage} />
              ) : (
                children
              )}
            </IonCol>
          </IonRow>
        </IonGrid>
      </IonContent>
    </IonPage>
  );
};

export default AppShell;