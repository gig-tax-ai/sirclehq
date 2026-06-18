import {
  IonApp,
  IonRouterOutlet,
  setupIonicReact
} from '@ionic/react';

import { IonReactRouter } from '@ionic/react-router';
import { Route } from 'react-router-dom';

import Home from './pages/Home';
import Dashboard from './pages/Dashboard';
import Transactions from './pages/Transactions';
import Mileage from './pages/Mileage';
import TaxEstimate from './pages/TaxEstimate';
import ExpenseSummary from './pages/ExpenseSummary';
import IncomeTrends from './pages/IncomeTrends';
import MonthlySummary from './pages/MonthlySummary';
import QuarterlyPayments from './pages/QuarterlyPayments';
import ExpenseChart from './pages/ExpenseChart';
import MonthlyProfitChart from './pages/MonthlyProfitChart';
import TaxRecommendations from './pages/TaxRecommendations';
import ReceiptUpload from './pages/ReceiptUpload';
import Receipts from './pages/Receipts';
import ReceiptDetail from './pages/ReceiptDetail';

import ProtectedRoute from './components/ProtectedRoute';

import '@ionic/react/css/core.css';
import '@ionic/react/css/normalize.css';
import '@ionic/react/css/structure.css';
import '@ionic/react/css/typography.css';
import '@ionic/react/css/padding.css';
import '@ionic/react/css/float-elements.css';
import '@ionic/react/css/text-alignment.css';
import '@ionic/react/css/text-transformation.css';
import '@ionic/react/css/flex-utils.css';
import '@ionic/react/css/display.css';

import './theme/variables.css';
import Profile from './pages/Profile';
import Settings from './pages/Settings';
import Security from './pages/Security';

setupIonicReact();

const App: React.FC = () => (
  <IonApp>
    <IonReactRouter>
      <IonRouterOutlet>

        <Route exact path="/" component={Home} />

        <ProtectedRoute exact path="/dashboard" component={Dashboard} />
        <ProtectedRoute exact path="/transactions" component={Transactions} />
        <ProtectedRoute exact path="/mileage" component={Mileage} />
        <ProtectedRoute exact path="/tax-estimate" component={TaxEstimate} />
        <ProtectedRoute exact path="/expense-summary" component={ExpenseSummary} />
        <ProtectedRoute exact path="/income-trends" component={IncomeTrends} />
        <ProtectedRoute exact path="/monthly-summary" component={MonthlySummary} />
        <ProtectedRoute exact path="/quarterly-payments" component={QuarterlyPayments} />
        <ProtectedRoute exact path="/expense-chart" component={ExpenseChart} />
        <ProtectedRoute exact path="/monthly-profit-chart" component={MonthlyProfitChart} />
        <ProtectedRoute exact path="/tax-recommendations" component={TaxRecommendations} />
        <ProtectedRoute exact path="/receipt-upload" component={ReceiptUpload} />
        <ProtectedRoute exact path="/receipts" component={Receipts} />
        <ProtectedRoute exact path="/receipt/:receiptId" component={ReceiptDetail} />
		<ProtectedRoute exact path="/profile" component={Profile} />
		<ProtectedRoute exact path="/settings" component={Settings} />
		<ProtectedRoute exact path="/security" component={Security} />

      </IonRouterOutlet>
    </IonReactRouter>
  </IonApp>
);

export default App;