"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { cn } from "@/lib/utils";

const links = [
  { href: "/", label: "Dashboard" },
  { href: "/prompts", label: "Prompts" },
  { href: "/datasets", label: "Datasets" },
  { href: "/runs/new", label: "New Run" },
  { href: "/runs/compare", label: "Compare" },
  { href: "/settings", label: "Settings" },
];

export function NavBar() {
  const pathname = usePathname();

  return (
    <nav className="flex items-center justify-between border-b border-border bg-background/95 px-6 py-3 backdrop-blur-sm">
      <span className="border-l-2 border-primary pl-2 text-sm font-semibold text-primary">
        bodhirax
      </span>
      <div className="flex items-center gap-4">
        {links.map((link) => (
          <Link
            key={link.href}
            href={link.href}
            className={cn(
              "text-sm text-muted-foreground hover:text-foreground",
              pathname === link.href && "text-foreground font-medium"
            )}
          >
            {link.label}
          </Link>
        ))}
      </div>
    </nav>
  );
}
