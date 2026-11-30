export default function Home() {
  return (
    <main className="flex flex-1 items-center justify-center p-8">
      <div className="w-full max-w-xl space-y-4">
        <h1 className="text-3xl font-semibold tracking-tight">CampusConnect</h1>
        <p className="text-zinc-600 dark:text-zinc-400">
          Frontend environment is ready. No application features have been
          implemented yet.
        </p>
        <p className="text-sm text-zinc-500 dark:text-zinc-500">
          Backend API documentation:{" "}
          <a
            className="font-medium underline underline-offset-4"
            href="http://localhost:8000/docs"
          >
            http://localhost:8000/docs
          </a>
        </p>
      </div>
    </main>
  );
}
