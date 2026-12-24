import { useState, useEffect } from 'react';

export default function PageTransition({ children }) {
  const [entering, setEntering] = useState(true);

  useEffect(() => {
    const timer = setTimeout(() => setEntering(false), 400);
    return () => clearTimeout(timer);
  }, []);

  return (
    <div className={`page-enter ${entering ? '' : 'page-enter-active'}`}>
      {children}
    </div>
  );
}
