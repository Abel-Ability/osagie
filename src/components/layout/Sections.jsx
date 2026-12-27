import React, { Fragment } from 'react';
import { useSectionSettings } from '@/lib/cms-client';

/**
 * Mark one page section. `id` must match the id in src/lib/page-sections.js.
 * Use it as a direct child of <Sections>.
 *
 * @param {{ id: string, children: React.ReactNode }} props
 */
export function Section({ children }) {
  return <>{children}</>;
}

/**
 * Renders its <Section> children in the admin order and hides the sections
 * that the admin turned off. It adds no wrapper element, so page layout stays.
 *
 * @param {{ page: string, children: React.ReactNode }} props
 */
export default function Sections({ page, children }) {
  const { isVisible, position } = useSectionSettings(page);

  const items = /** @type {any[]} */ (React.Children.toArray(children).filter(React.isValidElement));

  const ordered = items
    .map((child, index) => ({ child, index }))
    .sort((a, b) => position(a.child.props.id) - position(b.child.props.id) || a.index - b.index)
    .map(entry => entry.child);

  return (
    <>
      {ordered.map(child => {
        const id = child.props.id;
        if (!isVisible(id)) return null;
        return <Fragment key={id}>{child.props.children}</Fragment>;
      })}
    </>
  );
}
