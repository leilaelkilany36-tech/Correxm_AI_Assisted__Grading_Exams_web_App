import { ComponentProps } from "react";

type LogoProps = ComponentProps<"svg">;

export const Logo = (props: LogoProps) => (
    <svg
        viewBox="0 0 420 100"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        role="img"
        aria-label="Grade Flow"
        {...props}
    >
        <defs>
            <linearGradient id="grade-flow-mark" x1="8" y1="88" x2="96" y2="16" gradientUnits="userSpaceOnUse">
                <stop stopColor="#B276D0" />
                <stop offset="1" stopColor="#6733A0" />
            </linearGradient>
        </defs>
        <path d="M5 51c17 1 27 27 42 27 14 0 26-44 38-48 7-1 11 3 11 11v30c0 6-4 10-10 10H76" stroke="url(#grade-flow-mark)" strokeWidth="13" strokeLinecap="round" strokeLinejoin="round" />
        <path d="m45 15 25-9 26 9-26 10-25-10Z" fill="#49177F" />
        <path d="m53 19 17 7 17-7-2 13c-8 7-22 7-30 0l-2-13Z" fill="#A76CC5" />
        <path d="M96 15v15" stroke="#49177F" strokeWidth="3" strokeLinecap="round" />
        <circle cx="96" cy="32" r="3" fill="#49177F" />
        <text
            x="125"
            y="66"
            fill="#332544"
            style={{
                fontFamily: "var(--font-sans), system-ui, sans-serif",
                fontWeight: 650,
                fontSize: 42,
                letterSpacing: "-1.2px",
            }}
        >
            Grade Flow
        </text>
    </svg>
);
