"use client";

import * as React from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";

import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuGroup,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuPortal,
  DropdownMenuRadioGroup,
  DropdownMenuRadioItem,
  DropdownMenuSeparator,
  DropdownMenuSub,
  DropdownMenuSubContent,
  DropdownMenuSubTrigger,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Item,
  ItemContent,
  ItemDescription,
  ItemMedia,
  ItemTitle,
} from "@/components/ui/item";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
} from "@/components/ui/sidebar";
import {
  LayoutDashboard,
  FileText,
  ClipboardCheck,
  GraduationCap,
  BarChart3,
  Settings2Icon,
  ChevronsUpDownIcon,
  Users,
} from "lucide-react";
import { authClient } from "@/lib/auth-client";
import { HugeiconsIcon } from "@hugeicons/react";
import {
  ComputerIcon,
  MoonIcon,
  PaintBoardIcon,
  Settings02Icon,
  SunIcon,
} from "@hugeicons/core-free-icons";
import { useTheme } from "next-themes";
import { User } from "@/lib/auth-client";
import { Route } from "next";

type AppRole = "student" | "teacher" | "admin";

type NavItem = {
  title: string;
  url: string;
  icon: React.ReactNode;
  roles?: AppRole[];
};

const navItems: NavItem[] = [
  {
    title: "Dashboard",
    url: "/dashboard",
    icon: <LayoutDashboard />,
  },
  {
    title: "Users",
    url: "/dashboard/users",
    icon: <Users />,
    roles: ["admin"],
  },
  {
    title: "Classrooms",
    url: "/dashboard/classrooms",
    icon: <GraduationCap />,
  },
  {
    title: "Exams",
    url: "/dashboard/exams",
    icon: <FileText />,
  },
  {
    title: "Review Queue",
    url: "/dashboard/review",
    icon: <ClipboardCheck />,
    roles: ["teacher", "admin"],
  },
  {
    title: "Grades",
    url: "/dashboard/grades",
    icon: <BarChart3 />,
  },
  {
    title: "Settings",
    url: "/dashboard/settings",
    icon: <Settings2Icon />,
    roles: ["teacher", "admin"],
  },
];

interface DashboardSidebarProps {
  user: User;
}
export function DashboardSidebar({ user }: DashboardSidebarProps) {
  const pathname = usePathname();
  const { theme: currentTheme, setTheme } = useTheme();

  const role = (user as unknown as { role?: AppRole })?.role ?? "student";
  const visibleNavItems = navItems.filter(
    (item) => !item.roles || item.roles.includes(role),
  );

  const handleLogout = async () => {
    await authClient.signOut();
    window.location.href = "/";
  };

  const userInitials = user?.name
    ? user.name
        .split(" ")
        .map((n) => n[0])
        .join("")
        .toUpperCase()
    : "U";

  return (
    <Sidebar variant="inset">
      <SidebarHeader>
        <SidebarMenuButton
          size="lg"
          className="data-open:bg-sidebar-accent data-open:text-sidebar-accent-foreground justify-center"
        >
          <img src="/gradeflow-logo.svg" className="w-32!" alt="GradeFlow" />
        </SidebarMenuButton>
      </SidebarHeader>
      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Platform</SidebarGroupLabel>
          <SidebarMenu>
            {visibleNavItems.map((item) => (
              <SidebarMenuItem key={item.title}>
                <SidebarMenuButton
                  isActive={pathname === item.url}
                  render={
                    <Link
                      href={item.url as Route}
                      className="w-full flex items-center gap-2 h-full"
                    />
                  }
                >
                  {item.icon}
                  <span>{item.title}</span>
                </SidebarMenuButton>
              </SidebarMenuItem>
            ))}
          </SidebarMenu>
        </SidebarGroup>
      </SidebarContent>
      <SidebarFooter>
        <SidebarMenu>
          <SidebarMenuItem>
            <DropdownMenu>
              <DropdownMenuTrigger
                render={
                  <SidebarMenuButton
                    size="lg"
                    className="data-open:bg-sidebar-accent data-open:text-sidebar-accent-foreground"
                  />
                }
              >
                <Avatar>
                  <AvatarImage src={user?.image || ""} alt={user?.name || ""} />
                  <AvatarFallback className="rounded-lg">
                    {userInitials}
                  </AvatarFallback>
                </Avatar>
                <div className="grid flex-1 text-left text-sm leading-tight">
                  <span className="truncate font-medium">
                    {user?.name || "User"}
                  </span>
                  <span className="truncate text-xs">{user?.email || ""}</span>
                </div>
                <ChevronsUpDownIcon />
              </DropdownMenuTrigger>
              <DropdownMenuContent>
                <DropdownMenuGroup>
                  <DropdownMenuLabel>
                    <Item size="xs">
                      <ItemMedia>
                        <Avatar>
                          <AvatarImage
                            src={user?.image || ""}
                            alt={user?.name || ""}
                          />
                          <AvatarFallback>{userInitials}</AvatarFallback>
                        </Avatar>
                      </ItemMedia>
                      <ItemContent>
                        <ItemTitle>{user?.name || "User"}</ItemTitle>
                        <ItemDescription>{user?.email || ""}</ItemDescription>
                      </ItemContent>
                    </Item>
                  </DropdownMenuLabel>
                </DropdownMenuGroup>
                <DropdownMenuSeparator />
                <DropdownMenuGroup>
                  <DropdownMenuItem render={<Link href="/dashboard/account" />}>
                    <HugeiconsIcon icon={Settings02Icon} strokeWidth={2} />
                    Settings
                  </DropdownMenuItem>
                </DropdownMenuGroup>
                <DropdownMenuSub>
                  <DropdownMenuSubTrigger>
                    <HugeiconsIcon icon={PaintBoardIcon} strokeWidth={2} />
                    Theme
                  </DropdownMenuSubTrigger>
                  <DropdownMenuPortal>
                    <DropdownMenuSubContent>
                      <DropdownMenuGroup>
                        <DropdownMenuLabel>Appearance</DropdownMenuLabel>
                        <DropdownMenuRadioGroup
                          value={currentTheme}
                          onValueChange={setTheme}
                        >
                          <DropdownMenuRadioItem value="light">
                            <HugeiconsIcon icon={SunIcon} strokeWidth={2} />
                            Light
                          </DropdownMenuRadioItem>
                          <DropdownMenuRadioItem value="dark">
                            <HugeiconsIcon icon={MoonIcon} strokeWidth={2} />
                            Dark
                          </DropdownMenuRadioItem>
                          <DropdownMenuRadioItem value="system">
                            <HugeiconsIcon
                              icon={ComputerIcon}
                              strokeWidth={2}
                            />
                            System
                          </DropdownMenuRadioItem>
                        </DropdownMenuRadioGroup>
                      </DropdownMenuGroup>
                    </DropdownMenuSubContent>
                  </DropdownMenuPortal>
                </DropdownMenuSub>
                <DropdownMenuSeparator />
                <DropdownMenuGroup>
                  <DropdownMenuItem onClick={handleLogout}>
                    Log out
                  </DropdownMenuItem>
                </DropdownMenuGroup>
              </DropdownMenuContent>
            </DropdownMenu>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarFooter>
      <SidebarRail />
    </Sidebar>
  );
}
