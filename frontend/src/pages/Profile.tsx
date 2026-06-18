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

const Profile: React.FC = () => {
  const tokenExists = !!localStorage.getItem('token');

  return (
    <AppShell title="Profile">
      <IonGrid>
        <IonRow>
          <IonCol size="12" sizeMd="6">
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>Account Profile</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <p><strong>Status:</strong></p>

                <IonChip color={tokenExists ? 'success' : 'danger'}>
                  {tokenExists ? 'Authenticated' : 'Not Authenticated'}
                </IonChip>

                <p>
                  Your profile area will manage user identity, business details,
                  tax profile settings, and account preferences.
                </p>
              </IonCardContent>
            </IonCard>
          </IonCol>

          <IonCol size="12" sizeMd="6">
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>Business Profile</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <p><strong>Business Type:</strong> Independent / Gig Worker</p>
                <p><strong>Tax Strategy Mode:</strong> Active</p>
                <p><strong>Receipt Intelligence:</strong> Enabled</p>

                <IonButton expand="block" routerLink="/settings">
                  Manage Settings
                </IonButton>
              </IonCardContent>
            </IonCard>
          </IonCol>
        </IonRow>
      </IonGrid>
    </AppShell>
  );
};

export default Profile;