import { cn } from "@/lib/utils";
import { cva, type VariantProps } from "class-variance-authority";

const headingVariants = cva("space-y-1", {
  variants: {
    size: {
      default: "",
      small: "",
      large: "",
    },
  },
  defaultVariants: {
    size: "default",
  },
});

const pageTitleVariants = cva("font-bold tracking-tight", {
  variants: {
    size: {
      default: "text-xl sm:text-2xl lg:text-3xl",
      small: "text-lg sm:text-xl lg:text-2xl",
      large: "text-2xl sm:text-3xl lg:text-4xl",
    },
  },
  defaultVariants: {
    size: "default",
  },
});

const pageDescriptionVariants = cva("text-muted-foreground", {
  variants: {
    size: {
      default: "text-sm sm:text-base",
      small: "text-xs sm:text-sm",
      large: "text-base sm:text-lg",
    },
  },
  defaultVariants: {
    size: "default",
  },
});

export interface HeadingProps
  extends
    React.HTMLAttributes<HTMLDivElement>,
    VariantProps<typeof headingVariants> {
  title: string;
  description?: string;
}

export function Heading({
  title,
  description,
  size,
  className,
  ...props
}: HeadingProps) {
  return (
    <div className={cn(headingVariants({ size }), className)} {...props}>
      <h1 className={pageTitleVariants({ size })}>{title}</h1>
      {description && (
        <p className={cn(pageDescriptionVariants({ size }), "mt-1")}>
          {description}
        </p>
      )}
    </div>
  );
}
