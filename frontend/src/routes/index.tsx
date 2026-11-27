import { createFileRoute } from '@tanstack/react-router'
import { Link } from '@tanstack/react-router'
import { useAuthStore } from '../lib/auth'
import {
  BarChart3,
  Users,
  Shield,
} from 'lucide-react'

export const Route = createFileRoute('/')({ component: App })

function App() {
  const user = useAuthStore((s) => s.user)

  const dashboardTo = user?.role === 'admin' ? '/admin/dashboard' : user ? '/dashboard' : '/login'
  const dashboardLabel = user ? 'Go to Dashboard' : 'Get Started'

  return (
    <main className="page-wrap px-4 pb-8 pt-14">
      <section className="island-shell rise-in relative overflow-hidden rounded-[2rem] px-6 py-10 sm:px-10 sm:py-14">
        <div className="pointer-events-none absolute -left-20 -top-24 h-56 w-56 rounded-full bg-[radial-gradient(circle,rgba(79,184,178,0.32),transparent_66%)]" />
        <div className="pointer-events-none absolute -bottom-20 -right-20 h-56 w-56 rounded-full bg-[radial-gradient(circle,rgba(47,106,74,0.18),transparent_66%)]" />
        <p className="island-kicker mb-3">Academic Intelligence Operating System</p>
        <h1 className="display-title mb-5 max-w-3xl text-4xl leading-[1.02] font-bold tracking-tight text-[var(--sea-ink)] sm:text-6xl">
          See academic risk before End Semester exams
        </h1>
        <p className="mb-8 max-w-2xl text-base text-[var(--sea-ink-soft)] sm:text-lg">
          Students and staff can review published risk estimates and the academic
          records that influenced them.
        </p>
        <div className="flex flex-wrap gap-3">
          <Link
            to={dashboardTo}
            className="rounded-full border border-[rgba(50,143,151,0.3)] bg-[rgba(79,184,178,0.14)] px-5 py-2.5 text-sm font-semibold text-[var(--lagoon-deep)] no-underline transition hover:-translate-y-0.5 hover:bg-[rgba(79,184,178,0.24)]"
          >
            {dashboardLabel}
          </Link>
        </div>
      </section>

      <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {[
          {
            icon: <BarChart3 className="h-6 w-6 text-[#4fb8b2]" />,
            title: 'End Semester Risk',
            desc: 'Logistic regression estimates the chance of scoring below the academic support threshold.',
          },
          {
            icon: <Users className="h-6 w-6 text-[#4fb8b2]" />,
            title: 'Peer Matching',
            desc: 'Browse suggested study partners and send connection requests.',
          },
          {
            icon: <Shield className="h-6 w-6 text-[#4fb8b2]" />,
            title: 'Role-Based Dashboards',
            desc: 'Students see their own estimates, and teachers review estimates for their department.',
          },
        ].map(({ icon, title, desc }, index) => (
          <article
            key={title}
            className="island-shell feature-card rise-in rounded-2xl p-5"
            style={{ animationDelay: `${index * 90 + 80}ms` }}
          >
            <div className="mb-3">{icon}</div>
            <h2 className="mb-2 text-base font-semibold text-[var(--sea-ink)]">
              {title}
            </h2>
            <p className="m-0 text-sm text-[var(--sea-ink-soft)]">{desc}</p>
          </article>
        ))}
      </section>
    </main>
  )
}
