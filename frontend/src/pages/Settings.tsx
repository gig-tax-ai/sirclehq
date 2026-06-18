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

const Settings: React.FC = () => {
  return (
    <AppShell title="Settings">
      <IonGrid>
        <IonRow>
          <IonCol size="12" sizeMd="6">
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>Application Settings</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <p><strong>Theme:</strong> Dark Mode</p>
                <p><strong>Currency:</strong> USD</p>
                <p><strong>Date Format:</strong> US Standard</p>

                <IonChip color="success">Configured</IonChip>
              </IonCardContent>
            </IonCard>
          </IonCol>

          <IonCol size="12" sizeMd="6">
            <IonCard>
              <IonCardHeader>
                <IonCardTitle>Automation Settings</IonCardTitle>
              </IonCardHeader>

              <IonCardContent>
                <p><strong>AI Categorization:</strong> Enabled</p>
                <p><strong>Receipt OCR:</strong> Enabled</p>
                <p><strong>Auto-Matching:</strong> Enabled</p>

                <IonButton expand="block" routerLink="/tax-recommendations">
                  Open AI Tax Advisor
                </IonButton>
              </IonCardContent>
            </IonCard>
          </IonCol>
        </IonRow>
      </IonGrid>
    </AppShell>
  );
};

export default Settings;