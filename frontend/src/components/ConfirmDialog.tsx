import {
  IonAlert
} from '@ionic/react';

const ConfirmDialog: React.FC<{
  isOpen: boolean;
  header?: string;
  message?: string;
  confirmText?: string;
  cancelText?: string;
  onConfirm: () => void;
  onCancel: () => void;
}> = ({
  isOpen,
  header = 'Confirm Action',
  message = 'Are you sure you want to continue?',
  confirmText = 'Confirm',
  cancelText = 'Cancel',
  onConfirm,
  onCancel
}) => {
  return (
    <IonAlert
      isOpen={isOpen}
      header={header}
      message={message}
      buttons={[
        {
          text: cancelText,
          role: 'cancel',
          handler: onCancel
        },
        {
          text: confirmText,
          role: 'confirm',
          handler: onConfirm
        }
      ]}
      onDidDismiss={onCancel}
    />
  );
};

export default ConfirmDialog;