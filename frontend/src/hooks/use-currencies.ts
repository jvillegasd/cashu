"use client";

import { useQuery } from "@tanstack/react-query";
import { clientApi } from "@/lib/api-client";
import type { Currency } from "@/types";

export function useCurrencies() {
  return useQuery<Currency[]>({
    queryKey: ["currencies"],
    queryFn: () => clientApi.get<Currency[]>("/currencies"),
    staleTime: Infinity,
  });
}
