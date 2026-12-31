"use client";

import Link from "next/link";
import { useState } from "react";
import {
  Bell,
  Bookmark,
  CalendarDays,
  ChevronDown,
  ChevronRight,
  Clock,
  Clapperboard,
  Gamepad2,
  Globe,
  Grid3X3,
  Home,
  Image as ImageIcon,
  MapPin,
  Megaphone,
  MessageCircle,
  MoreHorizontal,
  Newspaper,
  Plus,
  Search,
  Share2,
  Smile,
  Sparkles,
  SquarePen,
  Store,
  ThumbsUp,
  Users,
  Video,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { VERIFIED_PROPERTY_FALLBACK } from "@/services/customerApi";

const FACTS = VERIFIED_PROPERTY_FALLBACK;

const LEFT_NAV = [
  { label: "Meta AI", icon: Sparkles, color: "text-sky-400" },
  { label: "Friends", icon: Users, color: "text-blue-400" },
  { label: "Memories", icon: Clock, color: "text-sky-300" },
  { label: "Saved", icon: Bookmark, color: "text-violet-400" },
  { label: "Groups", icon: Users, color: "text-sky-400" },
  { label: "Reels", icon: Clapperboard, color: "text-rose-400" },
  { label: "Marketplace", icon: Store, color: "text-cyan-400" },
  { label: "Feeds", icon: Newspaper, color: "text-blue-400" },
  { label: "Events", icon: CalendarDays, color: "text-rose-400" },
  { label: "Ads Manager", icon: Megaphone, color: "text-sky-400" },
  { label: "See more", icon: ChevronDown, color: "text-[#E4E6EB]" },
];

const STORIES = [
  { name: "Paromita C.", initials: "PC", bg: "from-zinc-700 to-zinc-900" },
  { name: "Tania Paul", initials: "TP", bg: "from-slate-700 to-slate-900" },
  { name: "Swati B.", initials: "SB", bg: "from-stone-700 to-stone-900" },
  { name: "Payel M.", initials: "PM", bg: "from-neutral-700 to-neutral-900" },
  { name: "Apurba M.", initials: "AM", bg: "from-zinc-600 to-zinc-800" },
];

const ORGANIC_TOP = [
  {
    id: "p1",
    author: "Subham Karmakar",
    initials: "SK",
    avatar: "bg-rose-700",
    time: "December 27 at 2:00 AM",
    meta: "Weekend drive · Jaipur",
    caption:
      "The richest feeling in the world is never having to do this alone. Every appointment. Every milestone. Finally slowing down for a quiet evening drive across South Jaipur.",
    likes: 184,
    comments: 29,
    visual: "South Jaipur evening skyline · Community photo (mocked)",
  },
  {
    id: "p2",
    author: "Jaipur Homeowners Group",
    initials: "JH",
    avatar: "bg-emerald-700",
    time: "5 hrs",
    meta: "Public group",
    caption:
      "Tonk Road is growing fast! Families planning for a 2027 move-in are mostly comparing spacious 3 BHK and 4 BHK gated townships near Chokhi Dhani.",
    likes: 76,
    comments: 18,
    visual: null,
  },
];

const ORGANIC_BOTTOM = {
  id: "p3",
  author: "Pink City Weekend Guide",
  initials: "PC",
  avatar: "bg-amber-700",
  time: "1 day",
  meta: "Lifestyle",
  caption:
    "Saturday plan sorted: chai near Malviya Nagar, sunset drive past Jawahar Circle, and dinner near Chokhi Dhani.",
  likes: 215,
  comments: 34,
  visual: null,
};

export default function FacebookDarkFeedPage() {
  const [notice, setNotice] = useState<string | null>(null);
  const [adLiked, setAdLiked] = useState(false);

  const showUpcoming = (feature: string) => {
    setNotice(`${feature} — Upcoming feature`);
    window.clearTimeout((window as unknown as { __pcTimer?: number }).__pcTimer);
    (window as unknown as { __pcTimer?: number }).__pcTimer = window.setTimeout(
      () => setNotice(null),
      2600
    );
  };

  return (
    <div className="min-h-dvh bg-[#18191A] text-[#E4E6EB]">
      {/* Sticky Dark Facebook Top Bar */}
      <header className="sticky top-0 z-30 border-b border-white/10 bg-[#242526]">
        <div className="mx-auto flex h-14 max-w-[1440px] items-center justify-between gap-2 px-3 sm:px-4">
          {/* Left: Logo + Search */}
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
              aria-label="Facebook Home"
              className="flex size-10 shrink-0 items-center justify-center rounded-full bg-[#0866FF] text-2xl font-bold leading-none text-white"
            >
              f
            </button>
            <button
              type="button"
              onClick={() => showUpcoming("Search Facebook")}
              className="hidden h-10 w-60 items-center gap-2 rounded-full bg-[#3A3B3C] px-3.5 text-sm text-[#B0B3B8] hover:bg-[#4E4F50] sm:flex"
            >
              <Search className="size-4 shrink-0" />
              Search Facebook
            </button>
          </div>

          {/* Center: 5 Navigation Icons */}
          <nav aria-label="Main navigation" className="hidden h-full items-center gap-1 md:flex">
            <button
              type="button"
              aria-label="Home"
              onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
              className="flex h-14 w-24 items-center justify-center border-b-[3px] border-[#0866FF] text-[#0866FF]"
            >
              <Home className="size-6 shrink-0" />
            </button>
            {[
              { label: "Reels", icon: Clapperboard },
              { label: "Marketplace", icon: Store },
              { label: "Groups", icon: Users },
              { label: "Gaming", icon: Gamepad2 },
            ].map(({ label, icon: Icon }) => (
              <button
                key={label}
                type="button"
                aria-label={label}
                onClick={() => showUpcoming(label)}
                className="flex h-12 w-24 items-center justify-center rounded-lg text-[#B0B3B8] hover:bg-[#3A3B3C]"
              >
                <Icon className="size-5 shrink-0" />
              </button>
            ))}
          </nav>

          {/* Right: Action Circles */}
          <div className="flex items-center gap-2">
            <button
              type="button"
              aria-label="Menu"
              onClick={() => showUpcoming("Menu")}
              className="flex size-10 shrink-0 items-center justify-center rounded-full bg-[#3A3B3C] text-[#E4E6EB] hover:bg-[#4E4F50]"
            >
              <Grid3X3 className="size-4 shrink-0" />
            </button>
            <button
              type="button"
              aria-label="Messenger"
              onClick={() => showUpcoming("Messenger")}
              className="relative flex size-10 shrink-0 items-center justify-center rounded-full bg-[#3A3B3C] text-[#E4E6EB] hover:bg-[#4E4F50]"
            >
              <MessageCircle className="size-4 shrink-0" />
              <span className="tabular absolute -right-0.5 -top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-bold text-white">
                1
              </span>
            </button>
            <button
              type="button"
              aria-label="Notifications"
              onClick={() => showUpcoming("Notifications")}
              className="relative flex size-10 shrink-0 items-center justify-center rounded-full bg-[#3A3B3C] text-[#E4E6EB] hover:bg-[#4E4F50]"
            >
              <Bell className="size-4 shrink-0" />
              <span className="tabular absolute -right-1 -top-0.5 flex h-4 items-center justify-center rounded-full bg-rose-600 px-1 text-[10px] font-bold text-white">
                20+
              </span>
            </button>
            <button
              type="button"
              aria-label="Profile"
              onClick={() => showUpcoming("Profile")}
              className="flex size-10 shrink-0 items-center justify-center rounded-full bg-zinc-700 text-xs font-semibold text-white ring-1 ring-white/10"
            >
              PD
            </button>
          </div>
        </div>
      </header>

      {/* 3-Column Dark Facebook Body */}
      <div className="mx-auto grid max-w-[1440px] grid-cols-1 gap-4 px-3 py-4 lg:grid-cols-[260px_minmax(0,620px)_280px] lg:justify-between lg:px-4">
        {/* Left Sidebar */}
        <aside className="sticky top-[72px] hidden h-[calc(100dvh-88px)] space-y-0.5 overflow-y-auto pr-1 lg:block">
          <button
            type="button"
            onClick={() => showUpcoming("Profile")}
            className="flex w-full items-center gap-3 rounded-lg px-2 py-2.5 text-left text-sm font-medium hover:bg-[#3A3B3C]"
          >
            <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-zinc-700 text-xs font-semibold text-white">
              PD
            </span>
            Pratyush Dutta
          </button>
          {LEFT_NAV.map(({ label, icon: Icon, color }) => (
            <button
              key={label}
              type="button"
              onClick={() => showUpcoming(label)}
              className="flex w-full items-center gap-3 rounded-lg px-2 py-2.5 text-left text-sm font-medium text-[#E4E6EB] hover:bg-[#3A3B3C]"
            >
              <span className="flex size-9 shrink-0 items-center justify-center rounded-full bg-[#242526]">
                <Icon className={cn("size-4 shrink-0", color)} />
              </span>
              {label}
            </button>
          ))}
        </aside>

        {/* Center Scrolling Feed */}
        <main className="mx-auto w-full max-w-[620px] space-y-4 pb-16">
          {/* Composer */}
          <section className="rounded-xl bg-[#242526] p-3.5 shadow-sm">
            <div className="flex items-center gap-2.5">
              <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-zinc-700 text-xs font-semibold text-white">
                PD
              </span>
              <button
                type="button"
                onClick={() => showUpcoming("Create post")}
                className="flex-1 rounded-full bg-[#3A3B3C] px-4 py-2.5 text-left text-sm text-[#B0B3B8] hover:bg-[#4E4F50]"
              >
                What&apos;s on your mind, Pratyush?
              </button>
              <button
                type="button"
                aria-label="Live video"
                onClick={() => showUpcoming("Live video")}
                className="hidden size-9 shrink-0 items-center justify-center rounded-full text-rose-500 hover:bg-[#3A3B3C] sm:flex"
              >
                <Video className="size-5 shrink-0" />
              </button>
              <button
                type="button"
                aria-label="Photo or video"
                onClick={() => showUpcoming("Photo / Video")}
                className="hidden size-9 shrink-0 items-center justify-center rounded-full text-emerald-500 hover:bg-[#3A3B3C] sm:flex"
              >
                <ImageIcon className="size-5 shrink-0" />
              </button>
              <button
                type="button"
                aria-label="Feeling or activity"
                onClick={() => showUpcoming("Feeling / Activity")}
                className="hidden size-9 shrink-0 items-center justify-center rounded-full text-amber-400 hover:bg-[#3A3B3C] sm:flex"
              >
                <Smile className="size-5 shrink-0" />
              </button>
            </div>
          </section>

          {/* Stories Row */}
          <section className="relative flex gap-2 overflow-x-auto pb-1">
            <button
              type="button"
              onClick={() => showUpcoming("Create story")}
              className="flex h-44 w-28 shrink-0 flex-col overflow-hidden rounded-xl bg-[#242526] text-left ring-1 ring-white/10"
            >
              <div className="flex flex-1 items-center justify-center bg-gradient-to-b from-zinc-700 to-zinc-800 text-lg font-bold text-white/80">
                PD
              </div>
              <div className="relative bg-[#242526] pb-2.5 pt-5 text-center">
                <span className="absolute -top-4 left-1/2 flex size-8 -translate-x-1/2 items-center justify-center rounded-full bg-[#0866FF] text-white ring-4 ring-[#242526]">
                  <Plus className="size-4 shrink-0" />
                </span>
                <span className="text-[11px] font-semibold text-[#E4E6EB]">Create story</span>
              </div>
            </button>
            {STORIES.map((s) => (
              <button
                key={s.name}
                type="button"
                onClick={() => showUpcoming(`Story: ${s.name}`)}
                className={cn(
                  "relative flex h-44 w-28 shrink-0 flex-col justify-between overflow-hidden rounded-xl bg-gradient-to-b p-2.5 text-left ring-1 ring-white/10",
                  s.bg
                )}
              >
                <span className="flex size-8 items-center justify-center rounded-full bg-slate-900 text-[10px] font-bold text-white ring-[3px] ring-[#0866FF]">
                  {s.initials}
                </span>
                <span className="text-[11px] font-semibold leading-tight text-white">
                  {s.name}
                </span>
              </button>
            ))}
            <button
              type="button"
              aria-label="More stories"
              onClick={() => showUpcoming("More stories")}
              className="sticky right-1 my-auto flex size-10 shrink-0 items-center justify-center rounded-full bg-[#3A3B3C] text-[#E4E6EB] shadow-lg ring-1 ring-white/10 hover:bg-[#4E4F50]"
            >
              <ChevronRight className="size-5 shrink-0" />
            </button>
          </section>

          {/* Organic Scrolling Posts ABOVE the Sponsored Ad */}
          {ORGANIC_TOP.map((post) => (
            <article key={post.id} className="overflow-hidden rounded-xl bg-[#242526] shadow-sm">
              <div className="flex items-start justify-between p-3.5">
                <div className="flex items-center gap-2.5">
                  <span
                    className={cn(
                      "flex size-10 shrink-0 items-center justify-center rounded-full text-xs font-bold text-white",
                      post.avatar
                    )}
                  >
                    {post.initials}
                  </span>
                  <div>
                    <p className="text-sm font-semibold text-[#E4E6EB]">{post.author}</p>
                    <p className="flex items-center gap-1 text-xs text-[#B0B3B8]">
                      {post.time} · {post.meta} · <Globe className="size-3 shrink-0" />
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1 text-[#B0B3B8]">
                  <button
                    type="button"
                    aria-label="More options"
                    onClick={() => showUpcoming("Post options")}
                    className="flex size-8 items-center justify-center rounded-full hover:bg-[#3A3B3C]"
                  >
                    <MoreHorizontal className="size-4 shrink-0" />
                  </button>
                  <button
                    type="button"
                    aria-label="Hide post"
                    onClick={() => showUpcoming("Hide post")}
                    className="flex size-8 items-center justify-center rounded-full hover:bg-[#3A3B3C]"
                  >
                    <X className="size-4 shrink-0" />
                  </button>
                </div>
              </div>
              <p className="px-3.5 pb-3 text-sm leading-relaxed text-[#E4E6EB]">{post.caption}</p>
              {post.visual && (
                <div className="flex h-64 items-center justify-center border-y border-white/5 bg-gradient-to-br from-zinc-800 via-zinc-900 to-black px-6 text-center text-xs text-[#B0B3B8]">
                  {post.visual}
                </div>
              )}
              <div className="flex items-center justify-between border-b border-white/10 px-3.5 py-2 text-xs text-[#B0B3B8]">
                <span className="tabular">{post.likes} likes</span>
                <span className="tabular">{post.comments} comments</span>
              </div>
              <div className="grid grid-cols-3 gap-1 p-1 text-xs font-semibold text-[#B0B3B8]">
                {["Like", "Comment", "Share"].map((action) => (
                  <button
                    key={action}
                    type="button"
                    onClick={() => showUpcoming(action)}
                    className="flex items-center justify-center gap-1.5 rounded-lg py-2 hover:bg-[#3A3B3C]"
                  >
                    {action === "Like" && <ThumbsUp className="size-4 shrink-0" />}
                    {action === "Comment" && <MessageCircle className="size-4 shrink-0" />}
                    {action === "Share" && <Share2 className="size-4 shrink-0" />}
                    {action}
                  </button>
                ))}
              </div>
            </article>
          ))}

          {/* ACTIVE SPONSORED ADVERTISEMENT — Mahima Palm Springs (Verified Facts Only) */}
          <article className="overflow-hidden rounded-xl bg-[#242526] ring-1 ring-[#0866FF]/40 shadow-md">
            <div className="flex items-start justify-between p-3.5">
              <div className="flex items-center gap-2.5">
                <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-white text-xs font-bold text-slate-900">
                  MPS
                </span>
                <div>
                  <p className="text-sm font-semibold text-[#E4E6EB]">{FACTS.project_name}</p>
                  <p className="flex items-center gap-1 text-xs text-[#B0B3B8]">
                    Sponsored · <Globe className="size-3 shrink-0" />
                  </p>
                </div>
              </div>
              <button
                type="button"
                aria-label="Ad options"
                onClick={() => showUpcoming("Ad options")}
                className="flex size-8 items-center justify-center rounded-full text-[#B0B3B8] hover:bg-[#3A3B3C]"
              >
                <MoreHorizontal className="size-4 shrink-0" />
              </button>
            </div>

            <p className="px-3.5 pb-3 text-sm leading-relaxed text-[#E4E6EB]">
              Discover <strong>{FACTS.project_name}</strong> — a {FACTS.property_type.toLowerCase()}{" "}
              on <strong>{FACTS.location.area}</strong> ({FACTS.location.landmark},{" "}
              {FACTS.location.distance_note.toLowerCase()}). Spacious{" "}
              <strong>{FACTS.configurations.join(" & ")}</strong> flats ({FACTS.size_range_sqft.display}).
              Possession due <strong>{FACTS.possession}</strong>.
            </p>

            <div className="border-y border-white/10 bg-[#0F172A] px-5 py-7 text-white">
              <p className="inline-flex items-center gap-1.5 text-xs text-slate-300">
                <MapPin className="size-3.5 shrink-0" />
                {FACTS.location.area} · {FACTS.location.landmark}
              </p>
              <h2 className="mt-2 text-2xl font-semibold tracking-tight">{FACTS.project_name}</h2>
              <div className="mt-4 grid grid-cols-3 gap-3 border-t border-white/15 pt-4 text-xs">
                <div>
                  <p className="text-slate-400">Configurations</p>
                  <p className="mt-0.5 font-semibold">3 BHK & 4 BHK</p>
                </div>
                <div>
                  <p className="text-slate-400">Sizes</p>
                  <p className="tabular mt-0.5 font-semibold">1,705–2,619 sq. ft.</p>
                </div>
                <div>
                  <p className="text-slate-400">Quoted Rate*</p>
                  <p className="tabular mt-0.5 font-semibold">{FACTS.pricing.display}</p>
                </div>
              </div>
              <p className="mt-3 text-[11px] leading-relaxed text-slate-400">
                *{FACTS.pricing.disclaimer}
              </p>
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 bg-[#3A3B3C]/60 px-3.5 py-3">
              <div>
                <p className="text-[11px] font-semibold uppercase tracking-wide text-[#B0B3B8]">
                  Possession: {FACTS.possession}
                </p>
                <p className="text-sm font-semibold text-[#E4E6EB]">
                  {FACTS.property_type} · Jaipur
                </p>
              </div>
              <div className="flex items-center gap-2">
                <Link
                  href="/property"
                  className="rounded-lg bg-[#3A3B3C] px-3.5 py-2 text-xs font-semibold text-[#E4E6EB] transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-[#4E4F50]"
                >
                  Explore Property
                </Link>
                <Link
                  href="/enquiry"
                  className="rounded-lg bg-[#0866FF] px-4 py-2 text-xs font-semibold text-white transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-[#1B74E4]"
                >
                  Enquire Now
                </Link>
              </div>
            </div>

            <div className="grid grid-cols-3 gap-1 p-1 text-xs font-semibold text-[#B0B3B8]">
              <button
                type="button"
                onClick={() => setAdLiked((v) => !v)}
                className={cn(
                  "flex items-center justify-center gap-1.5 rounded-lg py-2 hover:bg-[#3A3B3C]",
                  adLiked && "text-[#0866FF]"
                )}
              >
                <ThumbsUp className="size-4 shrink-0" />
                {adLiked ? "Liked" : "Like"}
              </button>
              <Link
                href="/enquiry"
                className="flex items-center justify-center gap-1.5 rounded-lg py-2 hover:bg-[#3A3B3C]"
              >
                <MessageCircle className="size-4 shrink-0" />
                Enquire
              </Link>
              <Link
                href="/enquiry-status"
                className="flex items-center justify-center gap-1.5 rounded-lg py-2 hover:bg-[#3A3B3C]"
              >
                <Clock className="size-4 shrink-0" />
                Track Status
              </Link>
            </div>
          </article>

          {/* Bottom Organic Post */}
          <article className="rounded-xl bg-[#242526] p-3.5 shadow-sm">
            <div className="flex items-center gap-2.5">
              <span
                className={cn(
                  "flex size-10 shrink-0 items-center justify-center rounded-full text-xs font-bold text-white",
                  ORGANIC_BOTTOM.avatar
                )}
              >
                {ORGANIC_BOTTOM.initials}
              </span>
              <div>
                <p className="text-sm font-semibold text-[#E4E6EB]">{ORGANIC_BOTTOM.author}</p>
                <p className="text-xs text-[#B0B3B8]">
                  {ORGANIC_BOTTOM.time} · {ORGANIC_BOTTOM.meta}
                </p>
              </div>
            </div>
            <p className="mt-3 text-sm leading-relaxed text-[#E4E6EB]">{ORGANIC_BOTTOM.caption}</p>
            <div className="mt-3 grid grid-cols-3 gap-1 border-t border-white/10 pt-1 text-xs font-semibold text-[#B0B3B8]">
              {["Like", "Comment", "Share"].map((action) => (
                <button
                  key={action}
                  type="button"
                  onClick={() => showUpcoming(action)}
                  className="flex items-center justify-center gap-1.5 rounded-lg py-2 hover:bg-[#3A3B3C]"
                >
                  {action}
                </button>
              ))}
            </div>
          </article>
        </main>

        {/* Right Sponsored Rail */}
        <aside className="sticky top-[72px] hidden h-fit space-y-3 lg:block">
          <p className="text-sm font-semibold text-[#B0B3B8]">Sponsored</p>
          <button
            type="button"
            onClick={() => showUpcoming("Aribase Ad")}
            className="flex w-full items-center gap-3 rounded-xl p-2 text-left hover:bg-[#242526]"
          >
            <div className="flex size-20 shrink-0 items-center justify-center rounded-lg bg-white text-center text-[10px] font-bold text-slate-900">
              ARIBASE
            </div>
            <div>
              <p className="text-sm font-medium text-[#E4E6EB]">Get Paid for Your Code Repos</p>
              <p className="text-xs text-[#B0B3B8]">aribase.com</p>
            </div>
          </button>
          <button
            type="button"
            onClick={() => showUpcoming("Adobe Ad")}
            className="flex w-full items-center gap-3 rounded-xl p-2 text-left hover:bg-[#242526]"
          >
            <div className="flex size-20 shrink-0 items-center justify-center rounded-lg bg-red-600 text-center text-xs font-bold text-white">
              Adobe
            </div>
            <div>
              <p className="text-sm font-medium text-[#E4E6EB]">Create better.</p>
              <p className="text-xs text-[#B0B3B8]">adobe.com</p>
            </div>
          </button>
        </aside>
      </div>

      {/* Floating New Message Button (mocked) */}
      <button
        type="button"
        aria-label="New message"
        onClick={() => showUpcoming("New message")}
        className="fixed bottom-5 right-5 z-30 flex size-12 items-center justify-center rounded-full bg-[#3A3B3C] text-[#E4E6EB] shadow-lg ring-1 ring-white/10 transition-transform duration-150 ease-out active:scale-[0.97] hover:bg-[#4E4F50]"
      >
        <SquarePen className="size-5 shrink-0" />
      </button>

      {/* Upcoming Feature Toast */}
      {notice && (
        <div
          role="status"
          aria-live="polite"
          className="fixed bottom-6 left-1/2 z-50 -translate-x-1/2 rounded-full bg-[#0866FF] px-5 py-2.5 text-sm font-semibold text-white shadow-xl"
        >
          {notice}
        </div>
      )}
    </div>
  );
}
