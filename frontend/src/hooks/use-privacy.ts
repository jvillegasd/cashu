import { useQuery, useMutation } from "@tanstack/react-query";
import { clientApi } from "@/lib/api-client";

interface ApiConsentStatus {
  privacy_policy_accepted_at: string | null;
  terms_accepted_at: string | null;
  privacy_policy_version: string | null;
}

export interface ConsentStatus {
  privacyPolicyAcceptedAt: string | null;
  termsAcceptedAt: string | null;
  privacyPolicyVersion: string | null;
}

function toConsentStatus(data: ApiConsentStatus): ConsentStatus {
  return {
    privacyPolicyAcceptedAt: data.privacy_policy_accepted_at,
    termsAcceptedAt: data.terms_accepted_at,
    privacyPolicyVersion: data.privacy_policy_version,
  };
}

export function useConsentStatus() {
  return useQuery({
    queryKey: ["privacy", "consent"],
    queryFn: async () => {
      const data = await clientApi.get<ApiConsentStatus>("/privacy/consent");
      return toConsentStatus(data);
    },
  });
}

export function useExportData() {
  return useMutation({
    mutationFn: async () => {
      const response = await fetch("/api/privacy/data/export");
      if (!response.ok) {
        throw new Error(`Export failed: ${response.status}`);
      }
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "cashu-data-export.zip";
      document.body.appendChild(a);
      a.click();
      document.body.removeChild(a);
      URL.revokeObjectURL(url);
    },
  });
}

export function useDeleteAccount() {
  return useMutation({
    mutationFn: (password: string) =>
      clientApi.request("/privacy/data", {
        method: "DELETE",
        body: JSON.stringify({ password }),
      }),
  });
}
