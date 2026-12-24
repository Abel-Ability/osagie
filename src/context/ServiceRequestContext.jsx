import React, { createContext, useContext, useState, useCallback } from 'react';

const ServiceRequestContext = createContext(null);

const VALID_TYPES = ['Service', 'Training', 'Interest', 'General'];

export function useServiceRequest() {
  return useContext(ServiceRequestContext);
}

export function ServiceRequestProvider({ children }) {
  const [isOpen, setIsOpen] = useState(false);
  const [type, setType] = useState('Service');
  const open = useCallback((nextType) => {
    setType(typeof nextType === 'string' && VALID_TYPES.includes(nextType) ? nextType : 'Service');
    setIsOpen(true);
  }, []);
  const close = useCallback(() => setIsOpen(false), []);

  return (
    <ServiceRequestContext.Provider value={{ isOpen, type, open, close }}>
      {children}
    </ServiceRequestContext.Provider>
  );
}
