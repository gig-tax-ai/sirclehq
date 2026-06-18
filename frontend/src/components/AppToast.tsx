import { IonToast } from '@ionic/react';

const AppToast: React.FC<{
  message: string;
  color?: string;
  isOpen: boolean;
  onDidDismiss: () => void;
}> = ({ message, color = 'primary', isOpen, onDidDismiss }) => {
  return (
    <IonToast
      isOpen={isOpen}
      message={message}
      duration={3000}
      color={color}
      position="top"
      onDidDismiss={onDidDismiss}
    />
  );
};

export default AppToast;