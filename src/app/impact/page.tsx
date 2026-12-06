import type { Metadata } from "next";
import Link from "next/link";
import { PageHero } from "@/components/ui/PageHero";
import { Section } from "@/components/ui/Section";
import { Card } from "@/components/ui/Card";
import { DotRing } from "@/components/ui/DotRing";
import { RevealOnScroll } from "@/components/ui/RevealOnScroll";
import { Button } from "@/components/ui/Button";
import { pageMetadata } from "@/lib/page-metadata";

export const metadata: Metadata = pageMetadata({
  title: "Impact",
  description:
    "Stand Up Sis has delivered Braintrust and is halfway through the Female Founders Progression Pilot with Social Ark — here's what we've done so far, and how we're building the systems to measure real impact.",
  path: "/impact",
});

const pastProgrammes = [
  {
    name: "Braintrust",
    dates: "2024 – June 2025",
    description:
      "An eight-month confidence-building programme for five young women, one session a month, ending in a weekend retreat in Peterborough. Our founder delivered the first four sessions, and the participants co-created and delivered the last four.",
  },
];

const metrics = [
  "Women supported",
  "Businesses started or grown",
  "Funding accessed by our community",
  "Mentors actively involved",
  "Workshops and programmes delivered",
  "Jobs created",
  "Participant-reported outcomes",
];

export default function ImpactPage() {
  return (
    <>
      <PageHero
        eyebrow="Impact"
        title="Our impact journey has started."
        description="We have delivered one eight-month programme and are halfway through a second. We collect feedback after every session and will publish what we learn."
        variant="mesh"
      />

      <Section>
        <div className="max-w-2xl">
          <h2 className="font-display text-2xl font-semibold sm:text-3xl">What we&apos;ve done so far</h2>
        </div>
        <div className="mt-10 grid gap-5 sm:grid-cols-2">
          {pastProgrammes.map((programme) => (
            <RevealOnScroll key={programme.name}>
              <Card className="h-full">
                <span className="text-xs font-semibold uppercase tracking-wide text-berry">{programme.dates}</span>
                <h3 className="mt-2 font-display text-xl font-semibold text-ink">{programme.name}</h3>
                <p className="mt-3 text-sm leading-relaxed text-ink-soft">{programme.description}</p>
              </Card>
            </RevealOnScroll>
          ))}
          <RevealOnScroll delay={45}>
            <Card className="h-full">
              <span className="text-xs font-semibold uppercase tracking-wide text-berry">Now running</span>
              <h3 className="mt-2 font-display text-xl font-semibold text-ink">
                Female Founders Progression Pilot
              </h3>
              <p className="mt-3 text-sm leading-relaxed text-ink-soft">
                A four-session pilot with Social Ark, halfway through its run. Session One covered goal setting
                and a social media workshop, and it closes with a Final Action Showcase on 6 January 2027.
              </p>
              <Link
                href="/programmes/female-founders-progression-pilot"
                className="mt-3 inline-block text-sm font-semibold text-deep hover:text-ink"
              >
                Learn more →
              </Link>
            </Card>
          </RevealOnScroll>
        </div>
      </Section>

      <Section>
        <div className="grid gap-12 lg:grid-cols-[0.8fr_1.2fr] lg:items-center">
          <div className="mx-auto">
            <DotRing size={260} filled={3} />
          </div>
          <div>
            <h2 className="font-display text-2xl font-semibold sm:text-3xl">Why we&apos;re building this now</h2>
            <div className="mt-5 space-y-4 text-lg leading-relaxed text-ink-soft">
              <p>
                Credible impact measurement matters to us as much as it matters to the councils, funders and
                partners we want to work with. Rather than publish figures before we have them, we&apos;re building the
                systems to track outcomes honestly, programme by programme.
              </p>
              <p>
                We&apos;re currently delivering our second programme, the{" "}
                <Link href="/programmes/female-founders-progression-pilot" className="font-semibold text-deep hover:text-ink">
                  Female Founders Progression Pilot
                </Link>
                , with Social Ark. We collect feedback after every session, and once it concludes with its Final
                Action Showcase, this page will begin to reflect real, verified numbers — not projections.
              </p>
            </div>
          </div>
        </div>
      </Section>

      <Section tone="deep">
        <div className="max-w-2xl">
          <h2 className="font-display text-2xl font-semibold sm:text-3xl">What we intend to measure</h2>
          <p className="mt-4 text-lg text-ink-soft">
            The metrics we&apos;re building our data collection around from day one.
          </p>
        </div>
        <RevealOnScroll>
          <ul className="mt-10 divide-y divide-ink/10 rounded-2xl border border-ink/8 bg-paper">
            {metrics.map((metric) => (
              <li key={metric} className="flex items-center gap-3 px-6 py-4">
                <span className="h-2 w-2 shrink-0 rounded-full bg-berry" aria-hidden="true" />
                <span className="text-sm font-semibold text-ink">{metric}</span>
              </li>
            ))}
          </ul>
        </RevealOnScroll>
      </Section>

      <Section>
        <Card className="mx-auto max-w-2xl text-center">
          <h2 className="font-display text-xl font-semibold text-ink">Want to help shape how we measure impact?</h2>
          <p className="mt-3 text-sm leading-relaxed text-ink-soft">
            If you&apos;re a funder, council or partner with a view on outcome measurement, we&apos;d welcome the conversation.
          </p>
          <div className="mt-5 flex justify-center">
            <Button href="/partnerships">Talk to us</Button>
          </div>
        </Card>
      </Section>
    </>
  );
}
