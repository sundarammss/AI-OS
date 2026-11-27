import { createFileRoute } from "@tanstack/react-router";
import { usePeerMatches, useSendPeerRequest, usePeerConnections } from "../lib/hooks";
import { useAuthStore } from "../lib/auth";
import { useState } from "react";
import { UserPlus, Users, Link2 } from "lucide-react";
import { isAxiosError } from "axios";
import type { PeerMatch } from "../lib/api";

export const Route = createFileRoute("/peers")({
  component: PeersPage,
});

function PeerCard({
  match,
  disabled,
  sending,
  onConnect,
}: {
  match: PeerMatch;
  disabled: boolean;
  sending: boolean;
  onConnect: (peerId: number) => void;
}) {
  return (
    <article className="rounded-xl border border-[var(--line)] bg-[var(--island-bg)] p-5 shadow-sm">
      <div className="mb-4 flex items-start justify-between gap-3">
        <h2 className="font-semibold text-[var(--sea-ink)]">{match.peer_name}</h2>
        <button
          type="button"
          onClick={() => onConnect(match.peer_id)}
          disabled={disabled}
          aria-label={`Connect with ${match.peer_name}`}
          className="inline-flex shrink-0 items-center gap-1.5 rounded-lg bg-primary px-3 py-1.5 text-xs font-medium text-on-primary hover:bg-primary-container disabled:opacity-60"
        >
          <UserPlus className="h-3.5 w-3.5" aria-hidden="true" />
          {sending ? "Sending…" : "Connect"}
        </button>
      </div>

      <p className="mb-2 text-sm font-medium text-[var(--sea-ink-soft)]">Shared courses</p>
      <ul className="divide-y divide-[var(--line)]">
        {match.shared_courses.map((course) => (
          <li key={`${course.course_code}:${course.semester}`} className="py-2 text-sm">
            <span className="font-medium text-[var(--sea-ink)]">{course.course_title}</span>
            <span className="block text-xs text-[var(--sea-ink-soft)]">
              {course.course_code} · {course.semester}
            </span>
          </li>
        ))}
      </ul>
    </article>
  );
}

function PeersPage() {
  const user = useAuthStore((s) => s.user);
  const isStudent = user?.role === "student";

  if (!isStudent) {
    return <TeacherConnectionsView />;
  }

  return <StudentPeerMatchView />;
}

/* ------------------------------------------------------------------ */
/*  Teacher / Admin: connections overview                             */
/* ------------------------------------------------------------------ */
function TeacherConnectionsView() {
  const { data: connections, isLoading } = usePeerConnections();
  const [search, setSearch] = useState("");

  const filtered = (connections ?? []).filter((c) => {
    const q = search.toLowerCase();
    return (
      c.student_a_name.toLowerCase().includes(q) ||
      c.student_b_name.toLowerCase().includes(q) ||
      (c.student_a_department ?? "").toLowerCase().includes(q) ||
      (c.student_b_department ?? "").toLowerCase().includes(q)
    );
  });

  return (
    <div className="mx-auto max-w-4xl px-4 py-10">
      <div className="flex items-center gap-3 mb-2">
        <Link2 className="h-8 w-8 text-indigo-600 dark:text-indigo-400" />
        <h1 className="text-3xl font-bold text-[var(--sea-ink)]">
          Peer Connections
        </h1>
      </div>
      <p className="text-[var(--sea-ink-soft)] mb-6">
        Students who have accepted each other's peer requests and are now connected.
      </p>

      <div className="mb-6">
        <input
          type="text"
          placeholder="Search by name or department…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full max-w-sm rounded-lg border border-[var(--line)] bg-[var(--island-bg)] px-4 py-2 text-sm text-[var(--sea-ink)] placeholder:text-[var(--sea-ink-soft)] focus:outline-none focus:ring-2 focus:ring-indigo-500"
        />
      </div>

      {isLoading && (
        <div className="flex items-center justify-center py-20">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-500 border-t-transparent" />
        </div>
      )}

      {!isLoading && !filtered.length && (
        <div className="rounded-xl border border-dashed border-[var(--line)] bg-[var(--island-bg)] p-12 text-center text-[var(--sea-ink-soft)]">
          <Users className="mx-auto mb-3 h-10 w-10 opacity-40" />
          <p>{search ? "No connections match your search." : "No peer connections yet."}</p>
        </div>
      )}

      {filtered.length > 0 && (
        <div className="overflow-hidden rounded-xl border border-[var(--line)]">
          <table className="w-full text-left text-sm">
            <thead className="bg-[var(--island-bg)]">
              <tr>
                <th className="px-4 py-3 font-medium text-[var(--sea-ink-soft)]">Student A</th>
                <th className="px-4 py-3 font-medium text-[var(--sea-ink-soft)]">Student B</th>
                <th className="px-4 py-3 font-medium text-[var(--sea-ink-soft)]">Connected On</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--line)]">
              {filtered.map((c) => (
                <tr key={c.request_id} className="hover:bg-[var(--island-bg)] transition-colors">
                  <td className="px-4 py-3">
                    <p className="font-medium text-[var(--sea-ink)]">{c.student_a_name}</p>
                    {c.student_a_department && (
                      <p className="text-xs text-[var(--sea-ink-soft)]">{c.student_a_department}</p>
                    )}
                  </td>
                  <td className="px-4 py-3">
                    <p className="font-medium text-[var(--sea-ink)]">{c.student_b_name}</p>
                    {c.student_b_department && (
                      <p className="text-xs text-[var(--sea-ink-soft)]">{c.student_b_department}</p>
                    )}
                  </td>
                  <td className="px-4 py-3 text-[var(--sea-ink-soft)] text-xs">
                    {new Date(c.connected_at).toLocaleDateString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

/* ------------------------------------------------------------------ */
/*  Student: peer match recommendations                               */
/* ------------------------------------------------------------------ */
function StudentPeerMatchView() {
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);

  const { data: result, isLoading, isError, error } = usePeerMatches(user?.id ?? null);
  const sendRequestMutation = useSendPeerRequest();
  const needsSignIn = isAxiosError(error) && error.response?.status === 401;

  return (
    <div className="mx-auto max-w-4xl px-4 py-10">
      <h1 className="text-3xl font-bold mb-2 text-[var(--sea-ink)]">
        Peer Matching
      </h1>
      <p className="text-[var(--sea-ink-soft)] mb-8">
        Find study partners who took the same courses in the same term.
      </p>

      {isLoading && (
        <div role="status" className="flex items-center justify-center py-20">
          <span className="sr-only">Loading peer matches…</span>
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-500 border-t-transparent" />
        </div>
      )}

      {isError && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-4 text-red-700 dark:border-red-800 dark:bg-red-900/30 dark:text-red-300">
          {needsSignIn ? (
            <button type="button" onClick={logout} className="underline">Sign in again to view your peer matches.</button>
          ) : "We couldn’t load your peer matches."}
        </div>
      )}

      {sendRequestMutation.isError && (
        <p role="alert" className="mb-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700 dark:border-red-800 dark:bg-red-900/30 dark:text-red-300">
          {isAxiosError<{ detail?: string }>(sendRequestMutation.error)
            ? sendRequestMutation.error.response?.data?.detail ?? "We couldn’t send the connection request."
            : "We couldn’t send the connection request."}
        </p>
      )}

      {sendRequestMutation.isSuccess && (
        <p role="status" className="mb-4 text-sm text-[var(--sea-ink)]">Connection request sent.</p>
      )}

      {result?.matches.length === 0 && (
        <p className="rounded-xl border border-dashed border-[var(--line)] p-8 text-center text-[var(--sea-ink-soft)]">
          No available classmates share your recorded courses and terms yet.
        </p>
      )}

      {!!result?.matches.length && (
        <div className="grid gap-5 sm:grid-cols-2">
          {result.matches.map((match) => (
            <PeerCard
              key={match.peer_id}
              match={match}
              disabled={sendRequestMutation.isPending}
              sending={sendRequestMutation.isPending && sendRequestMutation.variables === match.peer_id}
              onConnect={(peerId) => sendRequestMutation.mutate(peerId)}
            />
          ))}
        </div>
      )}
    </div>
  );
}
