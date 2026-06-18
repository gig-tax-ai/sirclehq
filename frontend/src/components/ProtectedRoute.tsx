import { Redirect, Route } from 'react-router-dom';

const ProtectedRoute = ({ component: Component, ...rest }: any) => {
  const token = localStorage.getItem('token');

  return (
    <Route
      {...rest}
      render={(props) =>
        token ? <Component {...props} /> : <Redirect to="/" />
      }
    />
  );
};

export default ProtectedRoute;