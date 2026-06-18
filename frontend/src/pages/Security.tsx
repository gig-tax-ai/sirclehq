import AppShell from '../components/AppShell';

import {
  IonCard,
  IonCardHeader,
  IonCardTitle,
  IonCardContent,
  IonGrid,
  IonRow,
  IonCol,
  IonChip,
  IonButton
} from '@ionic/react';

const Security: React.FC = () => {
  const tokenExists = !!localStorage.getItem('token');

  return (
    <AppShell title="Security">
      <IonGrid>
        <IonRow>
          <IonCol size="12" sizeMd="6">
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>Authentication</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <p><strong>JWT Session:</strong></p>

                <IonChip color={tokenExists ? 'success' : 'danger'}>
                  {tokenExists ? 'Active' : 'Inactive'}
                </IonChip>

                <p>
                  Protected routes are enabled. User-specific API calls are
                  authenticated and filtered by account.
                </p>
              </IonCardContent>
            </IonCard>
          </IonCol>

          <IonCol size="12" sizeMd="6">
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>Security Roadmap</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <p>Next production upgrades:</p>

                <ul>
                  <li>Refresh tokens</li>
                  <li>Password reset</li>
                  <li>Session timeout warning</li>
                  <li>Account activity audit log</li>
                  <li>Two-factor authentication later</li>
                </ul>

                <IonButton expand="block" routerLink="/dashboard">
                  Back To Dashboard
                </IonButton>
              </IonCardContent>
            </IonCard>
          </IonCol>
        </IonRow>
      </IonGrid>
    </AppShell>
  );
};

export default Security;