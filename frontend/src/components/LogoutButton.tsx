import { IonButton } from '@ionic/react';
import { logout } from '../services/api';

const LogoutButton: React.FC = () => {
  return (
    <IonButton
      color="danger"
      onClick={logout}
    >
      Logout
    </IonButton>
  );
};

export default LogoutButton;