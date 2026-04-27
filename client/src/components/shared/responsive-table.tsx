/**
 * Wraps a Table in a horizontally-scrollable container for mobile.
 * Use this around any <Table> that might overflow on small screens.
 */
export function ResponsiveTable({ children }: { children: React.ReactNode }) {
  return (
    <div className="rounded-lg border">
      <div className="overflow-x-auto">{children}</div>
    </div>
  );
}
