import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";
import { isAxiosError } from "axios";
import {
  columnFilteringFeature,
  createFilteredRowModel,
  createSortedRowModel,
  globalFilteringFeature,
  rowSortingFeature,
  sortFn_alphanumeric,
  sortFn_text,
  tableFeatures,
  useTable,
  type ColumnDef,
  type RowData,
  type SortingState,
} from "@tanstack/react-table";
import { useDashboardSummary, useRiskProfile } from "../lib/hooks";
import { useAuthStore } from "../lib/auth";
import type { CohortRiskRow, CourseDifficultyRow } from "../lib/api";
import {
  AlertTriangle,
  Users,
  BookOpen,
  ArrowUpDown,
  Search,
  Star,
  ArrowRight,
  Gauge,
} from "lucide-react";

export const Route = createFileRoute("/dashboard")({ component: Dashboard });

/* ── Helpers ──────────────────────────────────────────────────────────── */

function difficultyHeat(rating: number) {
  if (rating >= 0.75) return "bg-red-500";
  if (rating >= 0.55) return "bg-amber-500";
  return "bg-emerald-500";
}

const dataTableFeatures = tableFeatures({
  columnFilteringFeature,
  globalFilteringFeature,
  rowSortingFeature,
  filteredRowModel: createFilteredRowModel(),
  sortedRowModel: createSortedRowModel(),
  sortFns: {
    alphanumeric: sortFn_alphanumeric,
    text: sortFn_text,
  },
});

/* ── Student Risk Table Columns ───────────────────────────────────── */

const cohortColumns: ColumnDef<typeof dataTableFeatures, CohortRiskRow>[] = [
  {
    accessorKey: "student_name",
    header: "Student",
    cell: (info) => (
      <span className="font-medium">{info.getValue<string>()}</span>
    ),
  },
  { accessorKey: "department", header: "Department" },
  { accessorKey: "section", header: "Section" },
  { accessorKey: "batch", header: "Batch" },
  {
    accessorFn: (row) => row.risk.probability ?? undefined,
    id: "academic_risk",
    header: "End Semester risk",
    sortUndefined: "last",
    cell: (info) => {
      const risk = info.row.original.risk;
      return risk.probability == null
        ? <span className="text-sm text-[var(--ink-muted)]">{riskStatus(risk.status)}</span>
        : <span className="font-semibold tabular-nums">{formatRisk(risk.probability)}</span>;
    },
  },
  {
    accessorFn: (row) => row.risk.contributions.find((factor) => factor.impact > 0)?.feature,
    id: "top_factor",
    header: "Top risk factor",
    cell: (info) => {
      const factor = info.getValue<string | undefined>();
      return factor ? featureLabel(factor) : "—";
    },
  },
  {
    accessorFn: (row) => row.risk.exam_date,
    id: "exam_date",
    header: "Exam date",
    cell: (info) => {
      const date = info.getValue<string | null>();
      return date ? formatDate(date) : "—";
    },
  },
  {
    accessorFn: (row) => row.risk.support_threshold,
    id: "support_threshold",
    header: "Support threshold",
    cell: (info) => {
      const threshold = info.getValue<number | null>();
      return threshold == null ? "—" : `${threshold}%`;
    },
  },
  {
    accessorKey: "cis_score",
    header: "CIS Score",
    cell: (info) => {
      const v = info.getValue<number | null>();
      return v != null ? (
        <span className="font-bold text-[var(--sea-ink)]">{v.toFixed(1)}</span>
      ) : (
        <span className="text-sm text-[var(--sea-ink-soft)]">—</span>
      );
    },
  },
];

/* ── Course Heatmap Table Columns ─────────────────────────────────── */

const courseColumns: ColumnDef<typeof dataTableFeatures, CourseDifficultyRow>[] = [
  {
    accessorKey: "course_code",
    header: "Code",
    cell: (info) => (
      <span className="font-mono font-semibold">{info.getValue<string>()}</span>
    ),
  },
  { accessorKey: "course_title", header: "Course" },
  { accessorKey: "department", header: "Dept" },
  {
    accessorKey: "difficulty_rating",
    header: "Difficulty",
    cell: (info) => {
      const v = info.getValue<number>();
      return (
        <div className="flex items-center gap-2">
          <div
            className={`h-3 w-3 rounded-full ${difficultyHeat(v)}`}
          />
          <span className="text-sm">{(v * 100).toFixed(0)}%</span>
        </div>
      );
    },
  },
  { accessorKey: "enrollment_count", header: "Enrolled" },
];

/* ── Reusable DataTable ───────────────────────────────────────────── */

function DataTable<T extends RowData>({
  data,
  columns,
  searchPlaceholder,
}: {
  data: T[];
  columns: ColumnDef<typeof dataTableFeatures, T>[];
  searchPlaceholder: string;
}) {
  const [sorting, setSorting] = useState<SortingState>([]);
  const [globalFilter, setGlobalFilter] = useState("");

  const table = useTable({
    features: dataTableFeatures,
    data,
    columns,
    state: { sorting, globalFilter },
    onSortingChange: setSorting,
    onGlobalFilterChange: setGlobalFilter,
  });

  return (
    <div>
      {/* Search */}
      <div className="relative mb-4">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[var(--sea-ink-soft)]" />
        <input
          value={globalFilter}
          onChange={(e) => table.setGlobalFilter(e.target.value)}
          placeholder={searchPlaceholder}
          className="w-full rounded-xl border border-[var(--line)] bg-[var(--island-bg)] py-2.5 pl-10 pr-4 text-sm text-[var(--sea-ink)] placeholder:text-[var(--sea-ink-soft)] focus:outline-none focus:ring-2 focus:ring-[rgba(79,184,178,0.4)]"
        />
      </div>

      {/* Table */}
      <div className="overflow-x-auto rounded-xl border border-[var(--line)]">
        <table className="w-full text-left text-sm">
          <thead>
            {table.getHeaderGroups().map((hg) => (
              <tr
                key={hg.id}
                className="border-b border-[var(--line)] bg-[var(--island-bg)]"
              >
                {hg.headers.map((header) => (
                  <th
                    key={header.id}
                    onClick={header.column.getToggleSortingHandler()}
                    className="cursor-pointer select-none px-4 py-3 font-semibold text-[var(--sea-ink-soft)] transition hover:text-[var(--sea-ink)]"
                  >
                    <div className="flex items-center gap-1">
                      <table.FlexRender header={header} />
                      <ArrowUpDown className="h-3 w-3 opacity-40" />
                    </div>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody>
            {table.getRowModel().rows.map((row) => (
              <tr
                key={row.id}
                className="border-b border-[var(--line)] transition hover:bg-[var(--island-bg)]"
              >
                {row.getAllCells().map((cell) => (
                  <td key={cell.id} className="px-4 py-3">
                    <table.FlexRender cell={cell} />
                  </td>
                ))}
              </tr>
            ))}
            {table.getRowModel().rows.length === 0 && (
              <tr>
                <td
                  colSpan={columns.length}
                  className="px-4 py-8 text-center text-[var(--sea-ink-soft)]"
                >
                  No data found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

/* ── Dashboard Page ───────────────────────────────────────────────── */

function Dashboard() {
  const user = useAuthStore((state) => state.user);
  if (!user) return <Link to="/login" className="button-primary m-6">Sign in to view your dashboard</Link>;
  return user.role === "student"
    ? <StudentPersonalDashboard key={user.id} />
    : <StaffDashboard key={`${user.role}:${user.id}`} />;
}

function StaffDashboard() {
  const isAdvisor = useAuthStore((state) => state.user?.role === "advisor");
  const { data, isLoading, isError, error } = useDashboardSummary();
  const [batchFilter, setBatchFilter] = useState("");

  if (isLoading) {
    return (
      <main className="page-wrap px-4 py-12">
        <div className="flex items-center justify-center py-20">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-[rgba(79,184,178,0.3)] border-t-[rgba(79,184,178,1)]" />
          <span className="ml-3 text-[var(--sea-ink-soft)]">
            Loading dashboard…
          </span>
        </div>
      </main>
    );
  }

  if (isError) return <DashboardError error={error} />;

  if (!data) return null;

  const batchOptions = isAdvisor
    ? [...new Set(data.cohort_risks.map((r) => r.batch).filter(Boolean))] as string[]
    : [];

  const filteredCohortRisks = isAdvisor && batchFilter
    ? data.cohort_risks.filter((r) => r.batch === batchFilter)
    : data.cohort_risks;
  const reviewRows = [...filteredCohortRisks].sort(
    (a, b) => (b.risk.probability ?? -1) - (a.risk.probability ?? -1)
  );
  return (
    <main className="page-wrap px-4 pb-8 pt-8 flex-1">
      {/* Hero Header */}
      <section className="mb-10 overflow-hidden rounded-3xl bg-gradient-to-r from-emerald-500/10 via-teal-500/10 to-indigo-500/10 shadow-sm relative">
        <div className="absolute top-0 right-0 -m-16 h-48 w-48 rounded-full bg-emerald-500/20 blur-3xl"></div>
        <div className="absolute bottom-0 left-0 -m-16 h-48 w-48 rounded-full bg-teal-500/20 blur-3xl"></div>
        <div className="relative px-8 py-10 z-10 backdrop-blur-sm">
          <p className="island-kicker mb-2 text-emerald-600 dark:text-emerald-400">{isAdvisor ? "Teacher dashboard" : "Institution dashboard"}</p>
          <h1 className="font-headline text-3xl font-bold tracking-tight text-[var(--sea-ink)] sm:text-5xl">
            Institutional Intelligence
          </h1>
          <p className="mt-3 text-lg font-medium text-[var(--sea-ink-soft)] max-w-2xl">
            Review End Semester risk estimates for students and see how many have a published score.
          </p>
        </div>
      </section>

      {/* KPI Cards */}
      <section className="mb-8 grid gap-4 sm:grid-cols-3">
        <KPICard
          icon={<Users className="h-5 w-5" />}
          label="Total Students"
          value={data.total_students}
          color="text-blue-600 dark:text-blue-400"
          bg="bg-blue-50 dark:bg-blue-900/30"
        />
        <KPICard
          icon={<Gauge className="h-5 w-5" />}
          label="Students with a score"
          value={data.scored_students}
          color="text-emerald-600 dark:text-emerald-400"
          bg="bg-emerald-50 dark:bg-emerald-900/30"
        />
        <KPICard
          icon={<BookOpen className="h-5 w-5" />}
          label="Courses Tracked"
          value={data.course_heatmap.length}
          color="text-purple-600 dark:text-purple-400"
          bg="bg-purple-50 dark:bg-purple-900/30"
        />
      </section>

      {/* Cohort Risk Table */}
      <section className="bg-surface-container-lowest rounded-xl ghost-border ambient-shadow mb-8 rounded-2xl p-6">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-lg font-bold text-[var(--sea-ink)]">
            Student risk estimates
          </h2>
          {isAdvisor && batchOptions.length > 0 && (
            <div className="flex items-center gap-2">
              <label
                htmlFor="batch-filter"
                className="text-sm font-medium text-[var(--sea-ink-soft)]"
              >
                Batch
              </label>
              <select
                id="batch-filter"
                value={batchFilter}
                onChange={(e) => setBatchFilter(e.target.value)}
                className="rounded-xl border border-[var(--line)] bg-[var(--island-bg)] px-3 py-1.5 text-sm text-[var(--sea-ink)] focus:outline-none focus:ring-2 focus:ring-[rgba(79,184,178,0.4)]"
              >
                <option value="">All batches</option>
                {batchOptions.sort().map((b) => (
                  <option key={b} value={b}>
                    {b}
                  </option>
                ))}
              </select>
            </div>
          )}
        </div>
        <p className="mb-4 text-sm text-[var(--ink-muted)]">
          Each score estimates the chance of falling below the listed support threshold.
        </p>
        <DataTable
          data={reviewRows}
          columns={cohortColumns}
          searchPlaceholder="Search students, department…"
        />
      </section>

      {/* Course Heatmap Table */}
      <section className="bg-surface-container-lowest rounded-xl ghost-border ambient-shadow rounded-2xl p-6">
        <h2 className="mb-4 text-lg font-bold text-[var(--sea-ink)]">
          Course Difficulty Heatmap
        </h2>
        <DataTable
          data={data.course_heatmap}
          columns={courseColumns}
          searchPlaceholder="Search courses, departments…"
        />
      </section>
    </main>
  );
}

/* ── Student Personal Dashboard ───────────────────────────────────── */

function StudentPersonalDashboard() {
  const user = useAuthStore((state) => state.user);
  const { data, isLoading, isError, error } = useRiskProfile(user?.id ?? null);

  if (isLoading) return <main className="page-wrap px-4 py-12" role="status">Loading your dashboard…</main>;
  if (isError) return <DashboardError error={error} />;
  if (!data) return null;

  const { risk } = data;
  const name = data.student_name.trim().split(/\s+/)[0] || "there";
  return (
    <main className="dashboard-shell page-wrap px-4 pb-12 pt-8 sm:pt-10">
      <header className="mb-8">
        <h1 className="dashboard-title">Good to see you, {name}.</h1>
      </header>

      <section className="dashboard-hero mb-6 grid overflow-hidden lg:grid-cols-[minmax(0,1.2fr)_minmax(19rem,0.8fr)]" aria-labelledby="exam-risk-title">
        <div className="p-6 sm:p-8 lg:p-10">
          <h2 id="exam-risk-title" className="dashboard-section-title">End Semester risk</h2>
          <p className="mt-3 max-w-xl text-sm leading-6 text-[var(--ink-muted)] sm:text-base">
            {risk.probability == null
              ? risk.status === "insufficient_data"
                ? "There were too few usable academic records at the cutoff to estimate your risk."
                : "An estimate will appear here when one is published for your upcoming exam."
              : `Estimated chance of scoring below ${risk.support_threshold}% on your End Semester exam.`}
          </p>
          <Link to="/tasks" className="button-primary mt-7">
            Review your tasks
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>

        <div className="border-t border-[var(--border-subtle)] bg-[var(--canvas-tint)] p-6 sm:p-8 lg:border-l lg:border-t-0 lg:p-10">
          <p className="text-sm font-semibold text-[var(--ink-muted)]">Risk estimate</p>
          <p className="mt-2 text-3xl font-bold tabular-nums text-[var(--ink-strong)]">
            {risk.probability == null ? riskStatus(risk.status) : formatRisk(risk.probability)}
          </p>
          {risk.exam_date && (
            <p className="mt-3 text-sm text-[var(--ink-muted)]">Exam on {formatDate(risk.exam_date)}</p>
          )}
          {risk.cutoff_date && (
            <p className="mt-1 text-sm text-[var(--ink-muted)]">
              Based on records available at the {formatDate(risk.cutoff_date)} cutoff
            </p>
          )}
        </div>
      </section>

      <section className="grid gap-6 lg:grid-cols-[minmax(0,1.2fr)_minmax(19rem,0.8fr)]">
        {risk.contributions.length > 0 && (
          <section className="app-panel p-6 sm:p-7" aria-labelledby="signals-title">
            <h2 id="signals-title" className="dashboard-panel-title">What shaped your estimate</h2>
            <ul className="mt-4 divide-y divide-[var(--border-subtle)]">
              {risk.contributions.map((factor) => (
                <li key={factor.feature} className="flex flex-wrap justify-between gap-2 py-3 text-sm">
                  <span className="font-semibold">{featureLabel(factor.feature)}</span>
                  <span className={factor.impact > 0 ? "signal-risk" : "signal-positive"}>
                    {factor.impact > 0 ? "Raised estimate" : "Lowered estimate"}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        )}
        <section className="app-panel flex items-start gap-4 p-6 sm:p-7">
          <Star className="mt-1 h-5 w-5 text-[var(--accent)]" aria-hidden="true" />
          <div>
            <h2 className="dashboard-panel-title">Collaborative Interaction Score</h2>
            <p className="mt-2 text-xl font-bold tabular-nums">{data.cis_score?.toFixed(1) ?? "Unavailable"}</p>
          </div>
        </section>
      </section>
    </main>
  );
}

function formatRisk(probability: number) {
  return `${(probability * 100).toFixed(1)}%`;
}

function riskStatus(status: string) {
  return status === "insufficient_data" ? "Insufficient data" : "No estimate yet";
}

function formatDate(date: string) {
  return new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeZone: "UTC" }).format(new Date(date));
}

const featureNames: Record<string, string> = {
  latest_internal_mark: "Latest internal exam mark",
  mean_internal_mark: "Average internal exam mark",
  internal_mark_count: "Recorded internal exams",
  internal_mark_change: "Change in internal exam marks",
  attendance_share: "Recorded attendance rate",
  attendance_count: "Recorded attendance entries",
  assignments_due: "Assignments due",
  on_time_share: "On-time submission rate",
  outstanding_share: "Outstanding assignment rate",
  mean_quiz_score: "Average quiz score",
  quiz_count: "Completed quizzes",
};

function featureLabel(feature: string) {
  const name = feature.replace(/_missing$/, "");
  const label = featureNames[name] ?? name.replace(/_/g, " ");
  return name === feature ? label : `Missing ${label.toLowerCase()}`;
}

function DashboardError({ error }: { error: unknown }) {
  const logout = useAuthStore((state) => state.logout);
  const status = isAxiosError(error) ? error.response?.status : undefined;
  return (
    <main className="page-wrap px-4 py-12">
      <div className="app-panel p-6" role="alert">
        <AlertTriangle className="mb-3 h-6 w-6 text-[var(--risk-high)]" aria-hidden="true" />
        <p>{status === 401 ? "Sign in again to view academic risk." : status === 403 ? "Your account cannot view this dashboard." : "We couldn’t load your dashboard."}</p>
        {status === 401 && <Link to="/login" onClick={logout} className="button-primary mt-4">Sign in</Link>}
      </div>
    </main>
  );
}

/* ── KPI Card ─────────────────────────────────────────────────────── */

function KPICard({
  icon,
  label,
  value,
  color,
  bg,
  suffix = "",
}: {
  icon: React.ReactNode;
  label: string;
  value: number;
  color: string;
  bg: string;
  suffix?: string;
}) {
  return (
    <div className="bg-surface-container-lowest rounded-xl ghost-border ambient-shadow flex items-center gap-5 rounded-2xl p-6 transition-all hover:-translate-y-1 hover:shadow-xl relative overflow-hidden group">
      <div className="absolute -right-4 -top-4 opacity-10 blur-xl transform scale-150 transition-transform group-hover:scale-110">
        <div className={`h-24 w-24 rounded-full ${bg} ${color}`}></div>
      </div>
      <div className="relative flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl border border-[var(--line)] bg-white shadow-sm">
        <span className={`${color} [&>svg]:h-6 [&>svg]:w-6 [&>svg]:stroke-[2.3]`}>
          {icon}
        </span>
      </div>
      <div className="relative z-10 w-full min-w-0">
        <p className="text-xs font-bold text-[var(--sea-ink-soft)] uppercase tracking-wide truncate">{label}</p>
        <p className="mt-1 text-3xl font-extrabold tracking-tight text-[var(--sea-ink)] drop-shadow-sm">
          {value}{suffix}
        </p>
      </div>
    </div>
  );
}
