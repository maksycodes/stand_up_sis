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
  availability?: "Open" | "Waitlist" | "Coming soon" | "In progress";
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
      "A four-session pilot delivered with Social Ark, helping a first cohort of founders turn ambition into measurable progress — closing with a Final Action Showcase.",
    description:
      "Together with Social Ark, we're supporting a cohort of female entrepreneurs to turn their ambitions into measurable progress through practical workshops, mentorship and meaningful connections. The pilot runs across four stages — Vision to Action, Build & Implement, Showcase Prep and Action Showcase — ending with a Final Action Showcase where founders present their progress.",
    eligibility:
      "This cohort's founder places are filled and sessions are underway. Join the community to hear when the next cohort opens.",
    location: "East London (Canning Town)",
    dates: "Sessions 2, 10 & 18 December 2026 · Final Action Showcase 6 January 2027",
    availability: "In progress",
    ctaLabel: "Join the Community",
    ctaHref: "/community",
  },
];

