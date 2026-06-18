export const formatCurrency = (value: number | string | null | undefined) => {
  const numberValue = Number(value || 0);

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD'
  }).format(numberValue);
};

export const formatDate = (value: string | null | undefined) => {
  if (!value) return 'N/A';

  return new Date(value).toLocaleDateString('en-US');
};