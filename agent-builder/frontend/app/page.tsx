export default function Home() {
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-950 px-6 text-slate-100">
      <section className="max-w-2xl text-center">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-sky-400">
          Visual Agent Builder
        </p>
        <h1 className="mt-6 text-4xl font-semibold tracking-tight sm:text-6xl">
          Build and run agent workflows visually
        </h1>
        <p className="mt-6 text-lg leading-8 text-slate-300">
          Connect workflow nodes, test each execution, and deploy immutable
          agent versions through an API.
        </p>
      </section>
    </main>
  );
}
