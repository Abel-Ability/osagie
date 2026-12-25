import { Toaster } from "@/components/ui/toaster"
import { QueryClientProvider } from '@tanstack/react-query'
import { queryClientInstance } from '@/lib/query-client'
import { BrowserRouter as Router, Route, Routes } from 'react-router-dom';

const basename = import.meta.env.BASE_URL || '/'
import ScrollToTop from './components/ScrollToTop';
import { ThemeProvider } from '@/lib/ThemeProvider';
import { useAntiClone } from '@/hooks/useAntiClone';
import { AudioProvider } from './components/audio/AudioProvider';
import MuteButton from './components/audio/MuteButton';
import { AdminAuthProvider } from '@/context/AdminAuthContext';

import SiteLayout from '@/components/layout/SiteLayout';
import PageTransition from '@/components/layout/PageTransition';
import Home from '@/pages/Home';
import About from '@/pages/About';
import Publications from '@/pages/Publications';
import PublicationDetail from '@/pages/PublicationDetail';
import Gallery from '@/pages/Gallery';
import Software from '@/pages/Software';
import Services from '@/pages/Services';
import Training from '@/pages/Training';
import Payment from '@/pages/Payment';
import Contact from '@/pages/Contact';
import Terms from '@/pages/Terms';
import Admin from '@/pages/Admin';

function App() {
  useAntiClone();

  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClientInstance}>
        <AdminAuthProvider>
          <Router basename={basename}>
            <ScrollToTop />
            <PageTransition>
              <Routes>
                <Route element={<SiteLayout />}>
                  <Route path="/" element={<Home />} />
                  <Route path="/about" element={<About />} />
                  <Route path="/publications" element={<Publications />} />
                  <Route path="/publications/:slug" element={<PublicationDetail />} />
                  <Route path="/gallery" element={<Gallery />} />
                  <Route path="/software" element={<Software />} />
                  <Route path="/services" element={<Services />} />
                  <Route path="/training" element={<Training />} />
                  <Route path="/payment" element={<Payment />} />
                  <Route path="/contact" element={<Contact />} />
                  <Route path="/terms" element={<Terms />} />
                  <Route path="/admin" element={<Admin />} />
                </Route>
              </Routes>
            </PageTransition>
            <AudioProvider>
              <MuteButton />
            </AudioProvider>
          </Router>
          <Toaster />
        </AdminAuthProvider>
      </QueryClientProvider>
    </ThemeProvider>
  )
}

export default App
