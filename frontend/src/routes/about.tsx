import { createFileRoute } from '@tanstack/react-router'

export const Route = createFileRoute('/about')({
  component: About,
})

function About() {
  return (
    <main className="page-wrap px-4 py-12">
      <section className="island-shell rounded-2xl p-6 sm:p-8">
        <p className="island-kicker mb-2">About</p>
        <h1 className="display-title mb-3 text-4xl font-bold text-[var(--sea-ink)] sm:text-5xl">
          Academic risk estimates before End Semester exams
        </h1>
        <p className="m-0 max-w-3xl text-base leading-8 text-[var(--sea-ink-soft)]">
          AI-OS uses logistic regression to estimate the chance of scoring below
          the academic support threshold. The student and staff dashboards show
          published estimates and the academic records that influenced them.
        </p>
      </section>
    </main>
  )
}
