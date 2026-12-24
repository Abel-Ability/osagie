import { useEffect, useRef, useState } from 'react';

export function useScrollReveal(threshold = 0.15, delayMs = 0) {
  const ref = useRef(null);
  const [isVisible, setIsVisible] = useState(false);

  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          const timer = setTimeout(() => {
            setIsVisible(true);
            observer.unobserve(el);
          }, delayMs);
          return () => clearTimeout(timer);
        }
      },
      { threshold }
    );
    observer.observe(el);
    return () => observer.disconnect();
  }, [threshold, delayMs]);

  return { ref, isVisible };
}

export function useStaggeredReveal(count, { threshold = 0.15, baseDelay = 0, step = 80 } = {}) {
  const containerRef = useRef(null);
  const [items, setItems] = useState(Array.from({ length: count }, (_, i) => ({
    id: i,
    visible: false,
  })));

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;
    const children = el.querySelectorAll('[data-reveal-item]');
    const observers = Array.from(children).map((child, i) => {
      const observer = new IntersectionObserver(
        ([entry]) => {
          if (entry.isIntersecting) {
            const timer = setTimeout(() => {
              setItems(prev => prev.map((item, idx) => idx === i ? { ...item, visible: true } : item));
              observer.unobserve(child);
            }, baseDelay + i * step);
            return () => clearTimeout(timer);
          }
        },
        { threshold }
      );
      observer.observe(child);
      return () => observer.disconnect();
    });
    return () => observers.forEach(unobserve => unobserve());
  }, [threshold, baseDelay, step]);

  return { containerRef, items };
}