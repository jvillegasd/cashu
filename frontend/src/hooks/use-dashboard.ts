import { useQuery } from "@tanstack/react-query";
import apiClient from "@/lib/api-client";

/**
 * Dashboard hooks — these query computed endpoints that aggregate
 * data from transactions, budgets, and recurrent items.
 *
 * Note: Until dashboard endpoints exist on the backend, these will
 * return undefined. Components should handle the loading/empty state.
 */

export function usePeriodSummary(month?: string) {
  return useQuery({
    queryKey: ["dashboard", "summary", month],
    queryFn: () =>
      apiClient.get("/dashboard/summary", { params: month ? { month } : {} }).then((r) => r.data),
    enabled: false, // Enable when backend endpoint exists
  });
}

export function useSpendingBreakdown(month?: string) {
  return useQuery({
    queryKey: ["dashboard", "breakdown", month],
    queryFn: () =>
      apiClient.get("/dashboard/breakdown", { params: month ? { month } : {} }).then((r) => r.data),
    enabled: false, // Enable when backend endpoint exists
  });
}

export function useUpcomingPayments() {
  return useQuery({
    queryKey: ["dashboard", "upcoming"],
    queryFn: () => apiClient.get("/dashboard/upcoming").then((r) => r.data),
    enabled: false, // Enable when backend endpoint exists
  });
}
