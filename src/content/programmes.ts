export type ProgrammeCategory =
  | "Business & Entrepreneurship"
  | "Funding & Pitching"
  | "Mentorship"
  | "Career & Leadership"
  | "Community & Networking"
  | "Workshops & Events"
  | "Wellness";

export const programmeCategories: ProgrammeCategory[] = [
  "Business & Entrepreneurship",
  "Funding & Pitching",
  "Mentorship",
  "Career & Leadership",
  "Community & Networking",
  "Workshops & Events",
  "Wellness",
];

export type Programme = {
  slug: string;
  title: string;
  category: ProgrammeCategory;
  summary: string;
  description: string;
  eligibility?: string;
  location?: string;
  dates?: string;
  availability?: "Open" | "Waitlist" | "Coming soon" | "Running";
  ctaLabel: string;
  ctaHref: string;
};

/**
 * Add entries here as programmes are confirmed. The directory renders a
 * tasteful "coming soon" state for any category with no entries yet.
 */
export const programmes: Programme[] = [
  {
    slug: "female-founders-progression-pilot",
    title: "Female Founders Progression Pilot",
    category: "Business & Entrepreneurship",
    summary:
      "A four-session pilot with Social Ark, now running — helping a first cohort of founders turn ambition into measurable progress. Session One ran on 2 December; it closes with a Final Action Showcase in January.",
    description:
      "Together with Social Ark, we're supporting a cohort of female entrepreneurs to turn their ambitions into measurable progress through practical workshops, mentorship and meaningful connections. Session One ran on 2 December, covering goal setting and a social media workshop. The pilot continues through December, closing with a Final Action Showcase on 6 January 2027, where founders present their progress.",
    eligibility:
      "This cohort's founder places are filled and sessions are underway. Join the community to hear when the next cohort opens.",
    location: "East London (Canning Town)",
    dates: "Session 1 — 2 December 2026 (completed) · Sessions 2 & 3 — 10 & 18 December 2026 · Final Action Showcase — 6 January 2027",
    availability: "Running",
    ctaLabel: "Join the Community",
    ctaHref: "/community",
  },
];

