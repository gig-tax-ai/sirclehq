import {
  IonSpinner,
  IonCard,
  IonCardContent
} from '@ionic/react';

const LoadingOverlay: React.FC<{
  message?: string;
}> = ({ message = 'Loading...' }) => {
  return (
    <div
      style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        minHeight: '260px',
        width: '100%'
      }}
    >
      <IonCard
        style={{
          width: '100%',
          maxWidth: '420px',
          textAlign: 'center'
        }}
      >
        <IonCardContent>
          <IonSpinner />

          <p
            style={{
              marginTop: '16px',
              fontWeight: 600
            }}
          >
            {message}
          </p>
        </IonCardContent>
      </IonCard>
    </div>
  );
};

export default LoadingOverlay;