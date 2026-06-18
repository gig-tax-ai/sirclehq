import { useState } from 'react';

export const useConfirm = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [confirmConfig, setConfirmConfig] = useState({
    header: 'Confirm Action',
    message: 'Are you sure you want to continue?',
    confirmText: 'Confirm',
    cancelText: 'Cancel',
    onConfirm: () => {}
  });

  const confirm = ({
    header = 'Confirm Action',
    message = 'Are you sure you want to continue?',
    confirmText = 'Confirm',
    cancelText = 'Cancel',
    onConfirm
  }: {
    header?: string;
    message?: string;
    confirmText?: string;
    cancelText?: string;
    onConfirm: () => void;
  }) => {
    setConfirmConfig({
      header,
      message,
      confirmText,
      cancelText,
      onConfirm
    });

    setIsOpen(true);
  };

  const closeConfirm = () => {
    setIsOpen(false);
  };

  return {
    isOpen,
    confirmConfig,
    confirm,
    closeConfirm
  };
};