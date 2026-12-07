import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  Trash2,
  ExternalLink,
  Lock,
  Sun,
  Star,
  Calendar,
  CheckSquare,
  CheckCircle2,
  Mail,
  Bell,
  BellRing,
  CalendarPlus,
  Bookmark as BookmarkIcon,
} from 'lucide-react';
import { PreparationTask, Bookmark, TaskCategory } from '@/types';
import { apiClient } from '@/lib/api/client';
import { useAuth } from '@/context/AuthContext';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/ui/EmptyState';
import { LoadingSpinner } from '@/components/ui/LoadingSpinner';
import { WorkspaceCalendar, downloadTaskIcs, toIsoDate } from './WorkspaceCalendar';

type SmartList = 'MY_DAY' | 'IMPORTANT' | 'PLANNED' | 'ALL' | 'COMPLETED';

const CATEGORY_LABELS: Record<TaskCategory, string> = {
  DSA: 'DSA',
  SYSTEM_DESIGN: 'System Design',
  CORE_CS: 'Core CS',
  HR_BEHAVIORAL: 'HR & Behavioral',
  MOCK_INTERVIEW: 'Mock Interview',
};

export const WorkspaceView: React.FC = () => {
  const { role, currentUser } = useAuth();
  const [tasks, setTasks] = useState<PreparationTask[]>([]);
  const [bookmarks, setBookmarks] = useState<Bookmark[]>([]);
  const [loading, setLoading] = useState(true);

  const [activeList, setActiveList] = useState<SmartList>('ALL');
  const [categoryFilter, setCategoryFilter] = useState<TaskCategory | 'ALL'>('ALL');
  const [selectedCalendarDate, setSelectedCalendarDate] = useState<string | null>(null);

  // Add-task form
  const [newTitle, setNewTitle] = useState('');
  const [newDate, setNewDate] = useState('');
  const [newCompany, setNewCompany] = useState('');
  const [newCategory, setNewCategory] = useState<TaskCategory>('DSA');
  const [newImportant, setNewImportant] = useState(false);
  const [newReminder, setNewReminder] = useState(true);
  const [isAddingTask, setIsAddingTask] = useState(false);

  // Single email reminder feedback
  const [sendingReminder, setSendingReminder] = useState(false);
  const [reminderStatus, setReminderStatus] = useState<{
    type: 'success' | 'error';
    text: string;
  } | null>(null);

  useEffect(() => {
    if (role === 'PUBLIC_VISITOR') {
      setLoading(false);
      return;
    }

    const loadData = async () => {
      setLoading(true);
      try {
        const [fetchedTasks, fetchedBookmarks] = await Promise.all([
          apiClient.getWorkspaceTasks(),
          apiClient.getBookmarks(),
        ]);
        setTasks(fetchedTasks);
        setBookmarks(fetchedBookmarks);
      } finally {
        setLoading(false);
      }
    };

    loadData();
  }, [role]);

  const handleToggleTask = async (taskId: string) => {
    setTasks((prev) =>
      prev.map((t) => (t.id === taskId ? { ...t, isCompleted: !t.isCompleted } : t))
    );
    await apiClient.toggleTaskCompletion(taskId);
  };

  const handleToggleImportant = async (task: PreparationTask) => {
    const nextVal = !task.isImportant;
    setTasks((prev) => prev.map((t) => (t.id === task.id ? { ...t, isImportant: nextVal } : t)));
    try {
      await apiClient.updatePreparationTask(task.id, { isImportant: nextVal });
    } catch {
      setTasks((prev) => prev.map((t) => (t.id === task.id ? { ...t, isImportant: !nextVal } : t)));
    }
  };

  const handleToggleReminder = async (task: PreparationTask) => {
    const nextVal = !task.reminderEnabled;
    setTasks((prev) => prev.map((t) => (t.id === task.id ? { ...t, reminderEnabled: nextVal } : t)));
    try {
      await apiClient.updatePreparationTask(task.id, { reminderEnabled: nextVal });
    } catch {
      setTasks((prev) => prev.map((t) => (t.id === task.id ? { ...t, reminderEnabled: !nextVal } : t)));
    }
  };

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;

    setIsAddingTask(true);
    try {
      const effectiveDate = newDate || (activeList === 'MY_DAY' ? toIsoDate(new Date()) : undefined);
      const created = await apiClient.createPreparationTask({
        title: newTitle.trim(),
        targetDate: effectiveDate,
        companyName: newCompany.trim() || undefined,
        category: newCategory,
        isImportant: newImportant || activeList === 'IMPORTANT',
        reminderEnabled: newReminder,
      });
      setTasks((prev) => [created, ...prev]);
      setNewTitle('');
      if (!selectedCalendarDate) setNewDate('');
      setNewCompany('');
      setNewImportant(false);
    } finally {
      setIsAddingTask(false);
    }
  };

  const handleDeleteTask = async (taskId: string) => {
    setTasks((prev) => prev.filter((t) => t.id !== taskId));
    await apiClient.deletePreparationTask(taskId);
  };

  const handleRemoveBookmark = async (bookmark: Bookmark) => {
    setBookmarks((prev) => prev.filter((b) => b.id !== bookmark.id));
    await apiClient.toggleBookmark({
      contentType: bookmark.contentType,
      objectId: bookmark.objectId,
      title: bookmark.title,
      subtitle: bookmark.subtitle,
      link: bookmark.link,
    });
  };

  const handleSendReminderEmail = async () => {
    setSendingReminder(true);
    setReminderStatus(null);
    try {
      const res = await apiClient.sendWorkspaceReminder();
      setReminderStatus({
        type: 'success',
        text: res.message || `Reminder sent to ${currentUser?.email}.`,
      });
    } catch (err) {
      setReminderStatus({
        type: 'error',
        text: err instanceof Error ? err.message : 'Unable to send email reminder.',
      });
    } finally {
      setSendingReminder(false);
    }
  };

  const handleSelectCalendarDate = (date: string | null) => {
    setSelectedCalendarDate(date);
    setNewDate(date || '');
  };

  if (role === 'PUBLIC_VISITOR') {
    return (
      <div className="max-w-4xl mx-auto px-4 sm:px-6 py-10 sm:py-16">
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden grid grid-cols-1 md:grid-cols-12 shadow-sm">
          <div className="md:col-span-5">
            <img
              src="/images/prep-workspace.jpg"
              alt="Personal study workspace"
              className="w-full h-48 md:h-full object-cover"
            />
          </div>
          <div className="md:col-span-7 p-6 sm:p-10 flex flex-col justify-center space-y-4">
            <div className="w-11 h-11 rounded-lg bg-slate-100 text-slate-600 flex items-center justify-center">
              <Lock className="w-5 h-5" />
            </div>
            <h2 className="text-xl font-bold text-slate-900">Personal Workspace is Private</h2>
            <p className="text-xs sm:text-sm text-slate-600 leading-relaxed">
              Sign in with your @dau.ac.in account to access your tasks and bookmarks.
            </p>
            <div className="pt-1">
              <Link to="/login" className="block sm:inline-block">
                <Button variant="primary" className="w-full sm:w-auto">Sign In</Button>
              </Link>
            </div>
          </div>
        </div>
      </div>
    );
  }

  if (loading) {
    return <LoadingSpinner label="Loading personal workspace..." className="py-20" />;
  }

  const todayStr = toIsoDate(new Date());
  const completedCount = tasks.filter((t) => t.isCompleted).length;
  const pendingTasks = tasks.filter((t) => !t.isCompleted);
  const myDayCount = tasks.filter((t) => !t.isCompleted && t.targetDate === todayStr).length;
  const importantCount = tasks.filter((t) => !t.isCompleted && t.isImportant).length;
  const plannedCount = tasks.filter((t) => !t.isCompleted && Boolean(t.targetDate)).length;
  const progressPercent = tasks.length > 0 ? Math.round((completedCount / tasks.length) * 100) : 0;

  const filteredTasks = tasks.filter((t) => {
    if (selectedCalendarDate && t.targetDate !== selectedCalendarDate) return false;
    if (categoryFilter !== 'ALL' && (t.category || 'DSA') !== categoryFilter) return false;
    if (activeList === 'MY_DAY') return !t.isCompleted && t.targetDate === todayStr;
    if (activeList === 'IMPORTANT') return !t.isCompleted && Boolean(t.isImportant);
    if (activeList === 'PLANNED') return !t.isCompleted && Boolean(t.targetDate);
    if (activeList === 'COMPLETED') return t.isCompleted;
    return true;
  });

  const smartLists: Array<{
    id: SmartList;
    label: string;
    count: number;
    icon: React.ReactNode;
    accent: string;
  }> = [
    { id: 'MY_DAY', label: 'My Day', count: myDayCount, icon: <Sun className="w-4 h-4" />, accent: 'text-amber-600' },
    { id: 'IMPORTANT', label: 'Important', count: importantCount, icon: <Star className="w-4 h-4" />, accent: 'text-rose-600' },
    { id: 'PLANNED', label: 'Planned', count: plannedCount, icon: <Calendar className="w-4 h-4" />, accent: 'text-sky-600' },
    { id: 'ALL', label: 'All Tasks', count: tasks.length, icon: <CheckSquare className="w-4 h-4" />, accent: 'text-brand-600' },
    { id: 'COMPLETED', label: 'Completed', count: completedCount, icon: <CheckCircle2 className="w-4 h-4" />, accent: 'text-emerald-600' },
  ];

  const activeListLabel = smartLists.find((l) => l.id === activeList)?.label || 'All Tasks';

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      {/* Compact Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 pb-5 border-b border-slate-200">
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-2xl font-bold text-slate-900 tracking-tight">
            Personal Placement Workspace
          </h1>
          <Badge variant="brand" size="sm">Private</Badge>
          {currentUser?.stablePseudonym && (
            <span className="text-xs font-mono text-slate-500">
              {currentUser.stablePseudonym}
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <Button
            type="button"
            variant="secondary"
            size="sm"
            onClick={handleSendReminderEmail}
            isLoading={sendingReminder}
            disabled={pendingTasks.length === 0}
            leftIcon={<Mail className="w-4 h-4 text-brand-600" />}
            title={currentUser?.email ? `Send pending tasks summary to ${currentUser.email}` : 'Send pending reminder'}
          >
            Email Reminder ({pendingTasks.length})
          </Button>

          <div className="w-48 bg-white px-3 py-2 rounded-xl border border-slate-200 shadow-xs">
            <div className="flex items-center justify-between text-[11px] mb-1">
              <span className="font-semibold text-slate-600">Progress</span>
              <span className="font-bold text-brand-600 tabular-nums">{progressPercent}%</span>
            </div>
            <div className="w-full h-1.5 bg-slate-100 rounded-full overflow-hidden">
              <div
                className="h-full bg-brand-600 rounded-full transition-all duration-300"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
          </div>
        </div>
      </div>

      {reminderStatus && (
        <div
          role="status"
          className={`rounded-xl border px-4 py-2.5 text-xs flex items-center justify-between gap-2 ${
            reminderStatus.type === 'success'
              ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
              : 'bg-rose-50 border-rose-200 text-rose-800'
          }`}
        >
          <span>{reminderStatus.text}</span>
          <button
            type="button"
            onClick={() => setReminderStatus(null)}
            className="text-[11px] font-semibold underline"
          >
            Dismiss
          </button>
        </div>
      )}

      {/* 3-Pane Microsoft To Do Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Sidebar */}
        <aside className="lg:col-span-3 space-y-4">
          <div className="bg-white border border-slate-200 rounded-xl p-2.5 shadow-xs space-y-0.5">
            {smartLists.map((list) => {
              const active = activeList === list.id && !selectedCalendarDate;
              return (
                <button
                  key={list.id}
                  type="button"
                  onClick={() => {
                    setActiveList(list.id);
                    setSelectedCalendarDate(null);
                  }}
                  className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs font-medium transition-colors ${
                    active
                      ? 'bg-brand-50 text-brand-800 font-semibold'
                      : 'text-slate-700 hover:bg-slate-50'
                  }`}
                >
                  <span className="flex items-center gap-2.5">
                    <span className={active ? 'text-brand-600' : list.accent}>{list.icon}</span>
                    <span>{list.label}</span>
                  </span>
                  <span className="text-[11px] tabular-nums text-slate-500">
                    {list.count}
                  </span>
                </button>
              );
            })}
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-3 shadow-xs">
            <select
              aria-label="Filter by category"
              value={categoryFilter}
              onChange={(e) => setCategoryFilter(e.target.value as TaskCategory | 'ALL')}
              className="cp-select text-xs font-medium w-full"
            >
              <option value="ALL">All Categories</option>
              {(Object.keys(CATEGORY_LABELS) as TaskCategory[]).map((cat) => (
                <option key={cat} value={cat}>
                  {CATEGORY_LABELS[cat]}
                </option>
              ))}
            </select>
          </div>
        </aside>

        {/* Center Task Canvas */}
        <div className="lg:col-span-5 space-y-4">
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <h2 className="text-lg font-bold text-slate-900">Preparation Tasks</h2>
              <span className="text-xs text-slate-500">
                • {selectedCalendarDate || activeListLabel}
              </span>
            </div>
            {selectedCalendarDate && (
              <button
                type="button"
                onClick={() => handleSelectCalendarDate(null)}
                className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 hover:bg-slate-200 text-[11px] font-semibold"
              >
                Clear date
              </button>
            )}
          </div>

          {/* Add Task Card */}
          <form
            onSubmit={handleCreateTask}
            className="p-3.5 bg-white border border-slate-200 rounded-xl shadow-xs space-y-2.5"
          >
            <div className="flex flex-col sm:flex-row gap-2">
              <input
                type="text"
                value={newTitle}
                onChange={(e) => setNewTitle(e.target.value)}
                placeholder="Add a new preparation task (e.g. Implement Dijkstra with State)..."
                required
                className="cp-input text-xs sm:text-sm flex-1"
              />
              <Button
                type="submit"
                variant="primary"
                size="sm"
                className="w-full sm:w-auto shrink-0"
                isLoading={isAddingTask}
              >
                Add Task
              </Button>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs">
              <input
                type="date"
                aria-label="Task due date"
                value={newDate}
                onChange={(e) => setNewDate(e.target.value)}
                className="px-2 py-1 bg-slate-50 border border-slate-200 rounded text-xs text-slate-700"
                title="Target completion date"
              />
              <input
                type="text"
                value={newCompany}
                onChange={(e) => setNewCompany(e.target.value)}
                placeholder="Company (optional)"
                className="px-2 py-1 bg-slate-50 border border-slate-200 rounded text-xs text-slate-700 flex-1 min-w-[110px]"
              />
              <select
                aria-label="Task category"
                value={newCategory}
                onChange={(e) => setNewCategory(e.target.value as TaskCategory)}
                className="px-2 py-1 bg-slate-50 border border-slate-200 rounded text-xs text-slate-700"
              >
                {(Object.keys(CATEGORY_LABELS) as TaskCategory[]).map((cat) => (
                  <option key={cat} value={cat}>
                    {CATEGORY_LABELS[cat]}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => setNewImportant((v) => !v)}
                aria-label="Mark new task important"
                title={newImportant ? 'Important' : 'Mark as Important'}
                className={`p-1.5 rounded border transition-colors ${
                  newImportant
                    ? 'bg-rose-50 border-rose-200 text-rose-600'
                    : 'bg-white border-slate-200 text-slate-400 hover:text-rose-500'
                }`}
              >
                <Star className={`w-3.5 h-3.5 ${newImportant ? 'fill-rose-500' : ''}`} />
              </button>
              <button
                type="button"
                onClick={() => setNewReminder((v) => !v)}
                aria-label="Toggle new task email reminder"
                title={newReminder ? 'Email reminder on' : 'Email reminder off'}
                className={`p-1.5 rounded border transition-colors ${
                  newReminder
                    ? 'bg-brand-50 border-brand-200 text-brand-700'
                    : 'bg-white border-slate-200 text-slate-400 hover:text-slate-600'
                }`}
              >
                <Bell className="w-3.5 h-3.5" />
              </button>
            </div>
          </form>

          {/* Tasks List */}
          {filteredTasks.length === 0 ? (
            <EmptyState title="No tasks in this view" description="Add a task above to get started." />
          ) : (
            <div className="space-y-2">
              {filteredTasks.map((task) => {
                const isOverdue = !task.isCompleted && Boolean(task.targetDate && task.targetDate < todayStr);
                const isDueToday = !task.isCompleted && task.targetDate === todayStr;

                return (
                  <div
                    key={task.id}
                    className={`p-3 rounded-xl border transition-all flex items-start justify-between gap-2.5 ${
                      task.isCompleted
                        ? 'bg-slate-50/70 border-slate-200 text-slate-400'
                        : 'bg-white border-slate-200 shadow-xs hover:border-brand-300'
                    }`}
                  >
                    <div className="flex items-start gap-2.5 flex-1 min-w-0">
                      <input
                        type="checkbox"
                        checked={task.isCompleted}
                        onChange={() => handleToggleTask(task.id)}
                        className="w-4 h-4 mt-0.5 rounded-full text-brand-600 focus:ring-brand-500 border-slate-300 cursor-pointer"
                        id={`task-${task.id}`}
                      />
                      <div className="min-w-0 flex-1 space-y-1">
                        <label
                          htmlFor={`task-${task.id}`}
                          className={`block text-xs sm:text-sm font-medium cursor-pointer break-words ${
                            task.isCompleted ? 'line-through text-slate-400' : 'text-slate-800'
                          }`}
                        >
                          {task.title}
                        </label>

                        {(task.category || task.companyName || task.targetDate) && (
                          <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                            {task.category && (
                              <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 font-medium">
                                {CATEGORY_LABELS[task.category] || task.category}
                              </span>
                            )}
                            {task.companyName && (
                              <span className="px-1.5 py-0.5 rounded bg-brand-50 text-brand-700 border border-brand-200/80 font-medium">
                                {task.companyName}
                              </span>
                            )}
                            {task.targetDate && (
                              <span
                                className={`px-1.5 py-0.5 rounded font-medium tabular-nums ${
                                  isOverdue
                                    ? 'bg-rose-50 text-rose-700 border border-rose-200'
                                    : isDueToday
                                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                    : 'text-slate-500 bg-slate-50 border border-slate-200/70'
                                }`}
                              >
                                {isOverdue ? `Overdue • ${task.targetDate}` : isDueToday ? 'Today' : task.targetDate}
                              </span>
                            )}
                          </div>
                        )}
                      </div>
                    </div>

                    <div className="flex items-center gap-0.5 shrink-0">
                      <button
                        type="button"
                        onClick={() => handleToggleReminder(task)}
                        className={`p-1.5 rounded transition-colors ${
                          task.reminderEnabled
                            ? 'text-brand-600 bg-brand-50'
                            : 'text-slate-300 hover:text-slate-600 hover:bg-slate-100'
                        }`}
                        title={task.reminderEnabled ? 'Email reminder on' : 'Enable email reminder'}
                        aria-label="Toggle email reminder"
                      >
                        {task.reminderEnabled ? <BellRing className="w-3.5 h-3.5" /> : <Bell className="w-3.5 h-3.5" />}
                      </button>

                      {task.targetDate && (
                        <button
                          type="button"
                          onClick={() => downloadTaskIcs(task)}
                          className="p-1.5 text-slate-400 hover:text-brand-600 hover:bg-slate-100 rounded transition-colors"
                          title="Export calendar reminder (.ics)"
                          aria-label="Download calendar invite"
                        >
                          <CalendarPlus className="w-3.5 h-3.5" />
                        </button>
                      )}

                      <button
                        type="button"
                        onClick={() => handleToggleImportant(task)}
                        className={`p-1.5 rounded transition-colors ${
                          task.isImportant
                            ? 'text-rose-500 bg-rose-50'
                            : 'text-slate-300 hover:text-rose-500 hover:bg-slate-100'
                        }`}
                        title={task.isImportant ? 'Important' : 'Mark as Important'}
                        aria-label="Toggle important"
                      >
                        <Star className={`w-3.5 h-3.5 ${task.isImportant ? 'fill-rose-500' : ''}`} />
                      </button>

                      <button
                        type="button"
                        onClick={() => handleDeleteTask(task.id)}
                        className="p-1.5 text-slate-400 hover:text-rose-600 hover:bg-rose-50 rounded transition-colors"
                        title="Delete task"
                        aria-label="Delete task"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        {/* Right Pane: Side Calendar + Saved Bookmarks */}
        <div className="lg:col-span-4 space-y-5">
          <WorkspaceCalendar
            tasks={tasks}
            selectedDate={selectedCalendarDate}
            onSelectDate={handleSelectCalendarDate}
          />

          <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-xs space-y-3">
            <div className="flex items-center gap-2">
              <BookmarkIcon className="w-4 h-4 text-brand-600" />
              <h2 className="text-sm font-bold text-slate-900">
                Saved Bookmarks ({bookmarks.length})
              </h2>
            </div>

            {bookmarks.length === 0 ? (
              <p className="text-xs text-slate-400">No saved bookmarks yet.</p>
            ) : (
              <div className="space-y-2">
                {bookmarks.map((bm) => (
                  <div
                    key={bm.id}
                    className="p-2.5 bg-slate-50 border border-slate-200/80 rounded-lg flex items-center justify-between gap-2 hover:border-slate-300 transition-colors"
                  >
                    <div className="min-w-0 flex-1">
                      <span className="text-[10px] uppercase font-bold text-brand-600 block">
                        {bm.contentType}
                      </span>
                      {bm.link.startsWith('http') ? (
                        <a
                          href={bm.link}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-xs font-bold text-slate-900 hover:text-brand-600 truncate block"
                        >
                          {bm.title}
                        </a>
                      ) : (
                        <Link
                          to={bm.link}
                          className="text-xs font-bold text-slate-900 hover:text-brand-600 truncate block"
                        >
                          {bm.title}
                        </Link>
                      )}
                    </div>

                    <div className="flex items-center gap-1 shrink-0">
                      {bm.link.startsWith('http') ? (
                        <a
                          href={bm.link}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="p-1 text-slate-400 hover:text-brand-600 rounded"
                          title="Open resource"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                        </a>
                      ) : (
                        <Link
                          to={bm.link}
                          className="p-1 text-slate-400 hover:text-brand-600 rounded"
                          title="Open bookmark"
                        >
                          <ExternalLink className="w-3.5 h-3.5" />
                        </Link>
                      )}
                      <button
                        type="button"
                        onClick={() => handleRemoveBookmark(bm)}
                        className="p-1 text-slate-400 hover:text-rose-600 rounded"
                        title="Remove bookmark"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
