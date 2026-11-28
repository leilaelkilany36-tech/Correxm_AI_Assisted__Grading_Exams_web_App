import { ComponentProps } from "react";

type LogoProps = ComponentProps<"svg">;

export const Logo = (props: LogoProps) => (
    <svg
        viewBox="0 0 1610 456"
        fill="none"
        xmlns="http://www.w3.org/2000/svg"
        role="img"
        aria-label="GradeFlow"
        {...props}
    >
        <rect width="456" height="456" rx="114" className="fill-primary" />
        <g
            className="stroke-primary-foreground"
            strokeWidth="38"
            strokeLinecap="round"
            strokeLinejoin="round"
        >
            <path d="M114 247 180.5 313.5 332.5 161.5" />
            <path d="M256.5 161.5H332.5V237.5" />
        </g>
        <text
            x="504"
            y="293"
            className="fill-foreground"
            style={{
                fontFamily: "var(--font-sans), system-ui, sans-serif",
                fontWeight: 700,
                fontSize: 170,
            }}
        >
            GradeFlow
        </text>
    </svg>
);