import React, { useEffect, useLayoutEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { GraduationCap, Send } from "lucide-react";
import { motion, useScroll, useTransform } from "framer-motion";
import { useServiceRequest } from "@/context/ServiceRequestContext";

const ACTION_BASE_CLASS =
  "pointer-events-auto inline-flex items-center justify-center gap-1.5 font-semibold rounded-full shadow-lg hover:shadow-xl opacity-75 hover:opacity-100 focus:opacity-100 focus-visible:opacity-100 transition-all whitespace-nowrap cursor-pointer " +
  "p-3 sm:text-xs sm:p-2.5 md:text-sm lg:text-base md:px-4 md:py-2.5 lg:px-5 lg:py-3";

const BOTTOM_MARGIN = 16;

function getDocumentTop(el) {
  let top = 0;
  let node = el;
  while (node) {
    top += node.offsetTop;
    node = node.offsetParent;
  }
  return top;
}

export default function FloatingFYPButton() {
  const { open } = useServiceRequest();
  const stackRef = useRef(null);
  const [bounds, setBounds] = useState({ start: 0, end: 0 });
  // On phones the buttons sit at the bottom right and do not follow the hero.
  const [isMobile, setIsMobile] = useState(false);

  useEffect(() => {
    const query = window.matchMedia('(max-width: 767px)');
    const update = () => setIsMobile(query.matches);
    update();
    query.addEventListener('change', update);
    return () => query.removeEventListener('change', update);
  }, []);

  const { scrollYProgress } = useScroll();
  const y = useTransform(scrollYProgress, [0, 0.8], [bounds.start, bounds.end]);

  useLayoutEffect(() => {
    const measure = () => {
      const portrait = document.querySelector('[data-hero-portrait]');
      if (!portrait) return;
      const start = getDocumentTop(portrait);
      const stackHeight = stackRef.current?.offsetHeight || 0;
      const end = Math.max(start, window.innerHeight - stackHeight - BOTTOM_MARGIN);
      setBounds({ start, end });
    };

    measure();
    const settleTimers = [setTimeout(measure, 300), setTimeout(measure, 1000)];
    const observer = new ResizeObserver(measure);
    observer.observe(document.body);
    document.fonts?.ready.then(measure);
    window.addEventListener('resize', measure);
    window.addEventListener('load', measure);
    return () => {
      settleTimers.forEach(clearTimeout);
      observer.disconnect();
      window.removeEventListener('resize', measure);
      window.removeEventListener('load', measure);
    };
  }, []);

  const actions = [
    {
      label: "Student Tools",
      mobileLabel: "",
      href: "/student-tools",
      color: "bg-green-700 text-white hover:bg-green-800",
      icon: GraduationCap,
    },
    {
      label: "Request a Service",
      mobileLabel: "",
      onClick: () => open('Service'),
      color: "bg-gold text-white dark:text-navy hover:bg-gold/90",
      icon: Send,
    },
  ];

  return (
    <div
      className={`fixed z-[60] pointer-events-none ${
        isMobile
          ? 'right-2 bottom-3 mb-[env(safe-area-inset-bottom)]'
          : 'right-3 md:right-4 top-0 max-w-[calc(100vw-1.5rem)]'
      }`}
    >
      <motion.div
        ref={stackRef}
        style={isMobile ? undefined : { y }}
        className="flex flex-col items-end gap-1.5 md:gap-2"
      >
        {actions.map((a) => {
          const content = (
            <>
              <a.icon className="w-5 h-5 sm:w-3.5 sm:h-3.5 md:w-4 md:h-4 shrink-0" />
              <span className="hidden md:inline">{a.label}</span>
              {a.mobileLabel && <span className="md:hidden">{a.mobileLabel}</span>}
            </>
          );
          const className = `${a.color} ${ACTION_BASE_CLASS}`;

          return a.href ? (
            <Link key={a.label} to={a.href} className={className} aria-label={a.label} title={a.label}>
              {content}
            </Link>
          ) : (
            <button
              key={a.label}
              type="button"
              onClick={a.onClick}
              className={className}
              aria-label={a.label}
              title={a.label}
            >
              {content}
            </button>
          );
        })}
      </motion.div>
    </div>
  );
}

