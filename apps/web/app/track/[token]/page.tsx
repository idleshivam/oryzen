import { notFound } from "next/navigation";
import type { Metadata } from "next";
import { getPublicTracking } from "@/lib/api";

export const metadata: Metadata = {
  title: "Shipment Tracking — Oryzen",
  description: "Live shipment milestones and cleared customs documents.",
  robots: { index: false, follow: false },
  referrer: "no-referrer",
};

function formatDate(value: string | null) {
  if (!value) return "Not available";
  return new Intl.DateTimeFormat("en", {
    dateStyle: "medium",
    timeStyle: "short",
    timeZone: "UTC",
  }).format(new Date(value)) + " UTC";
}

export default async function PublicTrackingPage({
  params,
}: {
  params: Promise<{ token: string }>;
}) {
  const { token } = await params;
  const tracking = await getPublicTracking(token);
  if (!tracking) notFound();

  const waypoints = [
    tracking.origin,
    ...(tracking.current_location &&
    tracking.current_location !== tracking.origin &&
    tracking.current_location !== tracking.destination
      ? [tracking.current_location]
      : []),
    tracking.destination,
  ];

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-10 text-slate-900 sm:px-6">
      <div className="mx-auto max-w-4xl space-y-6">
        <header className="rounded-2xl bg-slate-950 p-6 text-white sm:p-8">
          <p className="text-sm font-semibold uppercase tracking-[0.16em] text-cyan-300">
            Oryzen shipment tracking
          </p>
          <div className="mt-4 flex flex-wrap items-start justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold sm:text-3xl">
                {tracking.reference_no}
              </h1>
              <p className="mt-2 text-slate-300">
                {tracking.origin} <span aria-hidden="true">→</span>{" "}
                {tracking.destination}
              </p>
            </div>
            <span className="rounded-full bg-cyan-300/15 px-3 py-1 text-sm font-semibold text-cyan-200">
              {tracking.status}
            </span>
          </div>
          <dl className="mt-7 grid gap-4 border-t border-white/15 pt-5 sm:grid-cols-3">
            <div>
              <dt className="text-xs uppercase tracking-wide text-slate-400">
                Estimated arrival
              </dt>
              <dd className="mt-1 font-medium">{formatDate(tracking.eta)}</dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-slate-400">
                Carrier / vessel
              </dt>
              <dd className="mt-1 font-medium">
                {[tracking.carrier, tracking.vessel, tracking.voyage_no]
                  .filter(Boolean)
                  .join(" · ") || "Not available"}
              </dd>
            </div>
            <div>
              <dt className="text-xs uppercase tracking-wide text-slate-400">
                Last reported location
              </dt>
              <dd className="mt-1 font-medium">
                {tracking.current_location ?? "Awaiting carrier update"}
              </dd>
            </div>
          </dl>
        </header>

        <section
          aria-labelledby="route-heading"
          className="rounded-2xl border border-slate-200 bg-white p-6"
        >
          <h2 id="route-heading" className="text-lg font-semibold">
            Route
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            Textual waypoints from the shipment and latest carrier report.
          </p>
          <ol className="mt-5 flex flex-col gap-3 sm:flex-row sm:items-center">
            {waypoints.map((waypoint, index) => (
              <li
                key={`${waypoint}-${index}`}
                className="flex min-w-0 items-center gap-3"
              >
                <span
                  className={`h-3 w-3 shrink-0 rounded-full ${
                    index === waypoints.length - 1
                      ? "bg-slate-300"
                      : "bg-cyan-600"
                  }`}
                />
                <span className="font-medium">{waypoint}</span>
                {index < waypoints.length - 1 && (
                  <span
                    aria-hidden="true"
                    className="hidden text-slate-300 sm:inline"
                  >
                    ───
                  </span>
                )}
              </li>
            ))}
          </ol>
        </section>

        <section
          aria-labelledby="milestones-heading"
          className="rounded-2xl border border-slate-200 bg-white p-6"
        >
          <h2 id="milestones-heading" className="text-lg font-semibold">
            Shipment milestones
          </h2>
          {tracking.milestones.length ? (
            <ol className="mt-5 space-y-5">
              {tracking.milestones.map((milestone, index) => (
                <li
                  key={`${milestone.occurred_at}-${index}`}
                  className="flex gap-4"
                >
                  <span
                    aria-hidden="true"
                    className="mt-1.5 h-2.5 w-2.5 shrink-0 rounded-full bg-cyan-600 ring-4 ring-cyan-50"
                  />
                  <div className="min-w-0 flex-1 border-b border-slate-100 pb-4 last:border-0 last:pb-0">
                    <div className="flex flex-wrap justify-between gap-x-4 gap-y-1">
                      <p className="font-medium">{milestone.title}</p>
                      <time
                        className="text-sm text-slate-500"
                        dateTime={milestone.occurred_at}
                      >
                        {formatDate(milestone.occurred_at)}
                      </time>
                    </div>
                    <p className="mt-1 text-sm text-slate-500">
                      {[milestone.stage, milestone.location]
                        .filter(Boolean)
                        .join(" · ")}
                    </p>
                  </div>
                </li>
              ))}
            </ol>
          ) : (
            <p className="mt-4 text-sm text-slate-500">
              Carrier milestones will appear here as updates are received.
            </p>
          )}
        </section>

        <section
          aria-labelledby="containers-heading"
          className="rounded-2xl border border-slate-200 bg-white p-6"
        >
          <h2 id="containers-heading" className="text-lg font-semibold">
            Containers
          </h2>
          {tracking.containers.length ? (
            <ul className="mt-4 divide-y divide-slate-100">
              {tracking.containers.map((container) => (
                <li
                  key={container.container_number}
                  className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"
                >
                  <div>
                    <p className="font-mono font-medium">
                      {container.container_number}
                    </p>
                    <p className="mt-1 text-sm text-slate-500">
                      Discharged {formatDate(container.discharge_date)}
                    </p>
                  </div>
                  <span className="rounded-full bg-slate-100 px-3 py-1 text-sm text-slate-700">
                    {container.status}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-4 text-sm text-slate-500">
              Container details are not available yet.
            </p>
          )}
        </section>

        <section
          aria-labelledby="documents-heading"
          className="rounded-2xl border border-slate-200 bg-white p-6"
        >
          <h2 id="documents-heading" className="text-lg font-semibold">
            Cleared customs documents
          </h2>
          {tracking.customs_documents.length ? (
            <ul className="mt-4 divide-y divide-slate-100">
              {tracking.customs_documents.map((document) => (
                <li
                  key={`${document.doc_type}-${document.name}`}
                  className="flex flex-wrap items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"
                >
                  <div>
                    <p className="font-medium">{document.name}</p>
                    <p className="text-sm text-slate-500">
                      {document.doc_type}
                    </p>
                  </div>
                  <a
                    className="rounded-lg border border-slate-300 px-3 py-2 text-sm font-semibold text-slate-700 hover:bg-slate-50"
                    href={document.file_url}
                    rel="noreferrer"
                    referrerPolicy="no-referrer"
                    target="_blank"
                  >
                    Download
                  </a>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-4 text-sm text-slate-500">
              Cleared customs documents are not available.
            </p>
          )}
        </section>

        <footer className="pb-4 text-center text-xs text-slate-500">
          This private link provides read-only shipment updates.
        </footer>
      </div>
    </main>
  );
}
