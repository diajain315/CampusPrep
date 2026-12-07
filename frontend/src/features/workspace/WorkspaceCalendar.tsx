import React, { useMemo, useState } from 'react';
import { ChevronLeft, ChevronRight, CalendarDays } from 'lucide-react';
import { PreparationTask } from '@/types';

export function toIsoDate(date: Date): string {
  const y = date.getFullYear();
  const m = String(date.getMonth() + 1).padStart(2, '0');
  const d = String(date.getDate()).padStart(2, '0');
  return `${y}-${m}-${d}`;
}

export function downloadTaskIcs(task: PreparationTask) {
  if (!task.targetDate) return;
  const compactDate = task.targetDate.replace(/-/g, '');
  const nowStamp = new Date().toISOString().replace(/[-:]/g, '').split('.')[0] + 'Z';
  const summary = task.companyName ? `${task.title} (${task.companyName})` : task.title;
  const escapedSummary = summary.replace(/[,;\\]/g, '\\$&');
  const ics = [
    'BEGIN:VCALENDAR',
    'VERSION:2.0',
    'PRODID:-//CampusPrep//DAU Workspace//EN',
    'BEGIN:VEVENT',
    `UID:campusprep-task-${task.id}@dau.ac.in`,
    `DTSTAMP:${nowStamp}`,
    `DTSTART;VALUE=DATE:${compactDate}`,
    `SUMMARY:${escapedSummary}`,
    'DESCRIPTION:CampusPrep task reminder.',
    'BEGIN:VALARM',
    'TRIGGER:PT9H',
    'ACTION:DISPLAY',
    `DESCRIPTION:Reminder: ${escapedSummary}`,
    'END:VALARM',
    'END:VEVENT',
    'END:VCALENDAR',
  ].join('\r\n');

  const blob = new Blob([ics], { type: 'text/calendar;charset=utf-8' });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = `campusprep-task-${task.id}.ics`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export interface WorkspaceCalendarProps {
  tasks: PreparationTask[];
  selectedDate: string | null;
  onSelectDate: (date: string | null) => void;
}

export const WorkspaceCalendar: React.FC<WorkspaceCalendarProps> = ({
  tasks,
  selectedDate,
  onSelectDate,
}) => {
  const todayStr = toIsoDate(new Date());
  const [viewDate, setViewDate] = useState(() => {
    const now = new Date();
    return new Date(now.getFullYear(), now.getMonth(), 1);
  });

  const year = viewDate.getFullYear();
  const month = viewDate.getMonth();
  const monthLabel = viewDate.toLocaleDateString(undefined, { month: 'long', year: 'numeric' });

  const tasksByDate = useMemo(() => {
    const map = new Map<string, PreparationTask[]>();
    for (const task of tasks) {
      if (!task.targetDate) continue;
      const list = map.get(task.targetDate) || [];
      list.push(task);
      map.set(task.targetDate, list);
    }
    return map;
  }, [tasks]);

  const calendarCells = useMemo(() => {
    const firstDayOfWeek = new Date(year, month, 1).getDay();
    const daysInMonth = new Date(year, month + 1, 0).getDate();
    const cells: Array<{ iso: string | null; day: number | null }> = [];
    for (let i = 0; i < firstDayOfWeek; i += 1) {
      cells.push({ iso: null, day: null });
    }
    for (let d = 1; d <= daysInMonth; d += 1) {
      const iso = `${year}-${String(month + 1).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
      cells.push({ iso, day: d });
    }
    return cells;
  }, [year, month]);

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-3">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <CalendarDays className="w-4 h-4 text-brand-600" />
          <h2 className="text-sm font-bold text-slate-900">{monthLabel}</h2>
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => {
              const now = new Date();
              setViewDate(new Date(now.getFullYear(), now.getMonth(), 1));
              onSelectDate(selectedDate === todayStr ? null : todayStr);
            }}
            className="px-2 py-1 text-[11px] font-semibold text-brand-700 hover:bg-brand-50 rounded transition-colors"
          >
            Today
          </button>
          <button
            type="button"
            aria-label="Previous month"
            onClick={() => setViewDate(new Date(year, month - 1, 1))}
            className="p-1 rounded hover:bg-slate-100 text-slate-600"
          >
            <ChevronLeft className="w-4 h-4" />
          </button>
          <button
            type="button"
            aria-label="Next month"
            onClick={() => setViewDate(new Date(year, month + 1, 1))}
            className="p-1 rounded hover:bg-slate-100 text-slate-600"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Day of week headers */}
      <div className="grid grid-cols-7 gap-1 text-center text-[10px] font-semibold uppercase text-slate-400">
        {['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'].map((d) => (
          <div key={d} className="py-1">
            {d}
          </div>
        ))}
      </div>

      {/* Days grid */}
      <div className="grid grid-cols-7 gap-1">
        {calendarCells.map((cell, idx) => {
          if (!cell.iso || !cell.day) {
            return <div key={`empty-${idx}`} className="h-8" />;
          }
          const dayTasks = tasksByDate.get(cell.iso) || [];
          const hasPending = dayTasks.some((t) => !t.isCompleted);
          const hasDoneOnly = dayTasks.length > 0 && !hasPending;
          const isSelected = selectedDate === cell.iso;
          const isToday = cell.iso === todayStr;

          return (
            <button
              key={cell.iso}
              type="button"
              onClick={() => onSelectDate(isSelected ? null : cell.iso)}
              className={`h-8 rounded-lg text-xs font-medium flex flex-col items-center justify-center transition-colors ${
                isSelected
                  ? 'bg-brand-600 text-white font-bold'
                  : isToday
                  ? 'bg-brand-50 text-brand-700 border border-brand-200 font-bold'
                  : 'text-slate-700 hover:bg-slate-100'
              }`}
              title={
                dayTasks.length > 0
                  ? `${dayTasks.length} task(s) on ${cell.iso}`
                  : `Filter or schedule on ${cell.iso}`
              }
            >
              <span className="leading-none tabular-nums">{cell.day}</span>
              {(hasPending || hasDoneOnly) && (
                <span
                  className={`w-1.5 h-1.5 rounded-full mt-0.5 ${
                    isSelected
                      ? 'bg-white'
                      : hasPending
                      ? cell.iso < todayStr
                        ? 'bg-rose-500'
                        : 'bg-amber-500'
                      : 'bg-emerald-500'
                  }`}
                />
              )}
            </button>
          );
        })}
      </div>
    </div>
  );
};
