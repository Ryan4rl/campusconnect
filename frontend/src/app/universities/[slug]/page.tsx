import { Suspense } from "react";
import UniversityWorkspace from "@/components/UniversityWorkspace";

async function Workspace({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  return <UniversityWorkspace slug={slug} />;
}

export default function UniversityPage({ params }: { params: Promise<{ slug: string }> }) {
  return (
    <Suspense fallback={<p className="text-zinc-600">Loading university…</p>}>
      <Workspace params={params} />
    </Suspense>
  );
}
