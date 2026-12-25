import React from 'react';
import { Link } from 'react-router-dom';
import { Lock } from 'lucide-react';

export default function AdminFloatingButton() {
  return (
    <Link
      to="/admin"
      className="fixed bottom-3 right-3 z-[70] inline-flex items-center gap-2 px-4 py-2.5 bg-gold text-white dark:text-navy font-semibold rounded-full shadow-lg hover:bg-gold/90 transition-colors"
      aria-label="Admin dashboard"
    >
      <Lock className="w-4 h-4" />
      Admin
    </Link>
  );
}
