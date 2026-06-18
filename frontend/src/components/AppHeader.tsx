import { useState } from 'react';

import {
  IonButtons,
  IonButton,
  IonTitle,
  IonToolbar,
  IonPopover,
  IonList,
  IonItem,
  IonLabel,
  IonIcon
} from '@ionic/react';

import {
  personCircleOutline,
  settingsOutline,
  shieldCheckmarkOutline,
  logOutOutline
} from 'ionicons/icons';

import { logout } from '../services/api';

const AppHeader: React.FC<{ title: string }> = ({ title }) => {
  const [popoverOpen, setPopoverOpen] = useState(false);
  const [popoverEvent, setPopoverEvent] = useState<any>(null);

  const openUserMenu = (event: any) => {
    setPopoverEvent(event.nativeEvent);
    setPopoverOpen(true);
  };

  return (
    <IonToolbar>
      <IonTitle>{title}</IonTitle>

      <IonButtons slot="end">
        <IonButton onClick={openUserMenu}>
          <IonIcon icon={personCircleOutline} slot="start" />
          Account
        </IonButton>
      </IonButtons>

      <IonPopover
        isOpen={popoverOpen}
        event={popoverEvent}
        onDidDismiss={() => setPopoverOpen(false)}
      >
        <IonList>
          <IonItem button routerLink="/profile" onClick={() => setPopoverOpen(false)}>
            <IonIcon icon={personCircleOutline} slot="start" />
            <IonLabel>Profile</IonLabel>
          </IonItem>

          <IonItem button routerLink="/settings" onClick={() => setPopoverOpen(false)}>
            <IonIcon icon={settingsOutline} slot="start" />
            <IonLabel>Settings</IonLabel>
          </IonItem>

          <IonItem button routerLink="/security" onClick={() => setPopoverOpen(false)}>
            <IonIcon icon={shieldCheckmarkOutline} slot="start" />
            <IonLabel>Security</IonLabel>
          </IonItem>

          <IonItem
            button
            color="danger"
            onClick={() => {
              setPopoverOpen(false);
              logout();
            }}
          >
            <IonIcon icon={logOutOutline} slot="start" />
            <IonLabel>Logout</IonLabel>
          </IonItem>
        </IonList>
      </IonPopover>
    </IonToolbar>
  );
};

export default AppHeader;