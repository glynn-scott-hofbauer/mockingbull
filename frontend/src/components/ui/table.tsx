import { ArrowDown, ArrowUp } from "lucide-react";
import { type ReactNode, useState } from "react";
import { cn } from "@/lib/cn";

export interface Column<Row> {
  id: string;
  label: string;
  cell: (row: Row) => ReactNode;
  sort?: (row: Row) => number | string | null; // leave out if sorting makes no sense
  right?: boolean;
  className?: string;
}

/** One table for the whole app: sortable, and scrolls sideways when there isn't room. */
export function DataTable<Row>({
  label,
  rows,
  columns,
  rowKey,
}: {
  label: string;
  rows: readonly Row[];
  columns: readonly Column<Row>[];
  rowKey: (row: Row) => string | number;
}) {
  const [order, setOrder] = useState<{ id: string; down: boolean } | null>(null);
  const by = order && columns.find((column) => column.id === order.id)?.sort;
  const sorted = by
    ? [...rows].sort((a, b) => {
        const [x, y] = [by(a), by(b)];
        if (x === null || y === null) return x === y ? 0 : x === null ? 1 : -1; // blanks last
        return (x < y ? -1 : x > y ? 1 : 0) * (order.down ? -1 : 1);
      })
    : rows;

  return (
    <div className="overflow-x-auto" tabIndex={0} role="region" aria-label={label}>
      <table className="w-full border-collapse text-left text-sm">
        <thead>
          <tr className="border-b text-xs text-muted">
            {columns.map((column) => {
              const active = order?.id === column.id ? order : null;
              const Arrow = active?.down ? ArrowDown : ArrowUp;
              return (
                <th
                  key={column.id}
                  scope="col"
                  aria-sort={active ? (active.down ? "descending" : "ascending") : undefined}
                  className={cn("h-9 px-4 font-medium whitespace-nowrap", column.right && "text-right")}
                >
                  {column.sort ? (
                    <button
                      type="button"
                      onClick={() => setOrder({ id: column.id, down: !active?.down })}
                      className={cn("inline-flex h-9 items-center gap-1 hover:text-ink", active && "text-ink", column.right && "flex-row-reverse")}
                    >
                      {column.label}
                      <Arrow className={cn("size-3", !active && "opacity-0")} />
                    </button>
                  ) : (
                    column.label
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {sorted.map((row) => (
            <tr key={rowKey(row)} className="border-b transition-colors last:border-0 hover:bg-raised/60">
              {columns.map((column) => (
                <td key={column.id} className={cn("h-11 px-4 whitespace-nowrap", column.right && "num text-right", column.className)}>
                  {column.cell(row)}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
