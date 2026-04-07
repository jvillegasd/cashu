"use client";

import {
  MutationCache,
  QueryCache,
  QueryClient,
  QueryClientProvider,
} from "@tanstack/react-query";
import { useState } from "react";
import { toast } from "sonner";
import i18n from "@/i18n/config";
import { ApiError } from "@/lib/api-client";

function showPermissionDeniedToast(error: unknown) {
  if (!(error instanceof ApiError) || error.status !== 403) return;

  const detail =
    error.body && typeof error.body === "object" && "detail" in error.body
      ? String((error.body as { detail: unknown }).detail)
      : null;

  toast.error(detail || i18n.t("errors.permissionDenied"));
}

export function QueryProvider({ children }: { children: React.ReactNode }) {
  const [queryClient] = useState(
    () =>
      new QueryClient({
        queryCache: new QueryCache({
          onError: showPermissionDeniedToast,
        }),
        mutationCache: new MutationCache({
          onError: showPermissionDeniedToast,
        }),
        defaultOptions: {
          queries: {
            staleTime: 60 * 1000,
            refetchOnWindowFocus: false,
          },
        },
      })
  );

  return (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
}
