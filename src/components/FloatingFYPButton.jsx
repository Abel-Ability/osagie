import React from "react";
import { Link } from "react-router-dom";
import { GraduationCap, Send, ClipboardList } from "lucide-react";
import { useServiceRequest } from "@/context/ServiceRequestContext";

export default function FloatingFYPButton() {
  const { open } = useServiceRequest();

  const buttonClass =
    "bg-gold text-navy inline-flex items-center justify-center gap-2 p-2.5 sm:px-4 sm:py-2.5 text-sm font-semibold rounded-full shadow-lg hover:shadow-xl opacity-[0.35] hover:opacity-100 focus:opacity-100 focus-visible:opacity-100 transition-all whitespace-nowrap cursor-pointer";

  return (
    <div
      className="z-[60] fixed bottom-5 right-4 sm:bottom-auto sm:top-1/2 sm:right-4 sm:-translate-y-1/2 flex flex-col items-end gap-2 sm:gap-2.5"
      style={{ maxWidth: "calc(100vw - 1.5rem)", pointerEvents: "auto" }}
    >
      <Link to="/software" className={buttonClass} aria-label="Uniabuja Student Tools" title="Uniabuja Student Tools">
        <GraduationCap className="w-5 h-5 shrink-0" />
        <span className="hidden sm:inline">Uniabuja Student Tools</span>
      </Link>
      <button type="button" onClick={() => open('Service')} className={buttonClass} aria-label="Request a Service" title="Request a Service">
        <Send className="w-5 h-5 shrink-0" />
        <span className="hidden sm:inline">Request a Service</span>
      </button>
      <button type="button" onClick={() => open('Interest')} className={buttonClass} aria-label="Register Interest" title="Register Interest">
        <ClipboardList className="w-5 h-5 shrink-0" />
        <span className="hidden sm:inline">Register Interest</span>
      </button>
    </div>
  );
}