import { useState } from 'react';

export const useToast = () => {
  const [toastMessage, setToastMessage] = useState('');
  const [toastColor, setToastColor] = useState('primary');
  const [showToast, setShowToast] = useState(false);

  const showSuccess = (message: string) => {
    setToastMessage(message);
    setToastColor('success');
    setShowToast(true);
  };

  const showError = (message: string) => {
    setToastMessage(message);
    setToastColor('danger');
    setShowToast(true);
  };

  const showInfo = (message: string) => {
    setToastMessage(message);
    setToastColor('primary');
    setShowToast(true);
  };

  const hideToast = () => {
    setShowToast(false);
  };

  return {
    toastMessage,
    toastColor,
    showToast,
    showSuccess,
    showError,
    showInfo,
    hideToast
  };
};