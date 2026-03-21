import Link from "next/link";

export default function LoginPage() {
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tighter text-on-surface">
          Welcome back
        </h1>
        <p className="text-on-surface-variant mt-1">
          Sign in to your Cashu account
        </p>
      </div>
      <div className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 space-y-6">
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            Email
          </label>
          <input
            type="email"
            placeholder="you@example.com"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
          />
        </div>
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            Password
          </label>
          <input
            type="password"
            placeholder="Enter your password"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
          />
        </div>
        <button className="w-full bg-primary text-on-primary py-3 rounded font-bold text-sm hover:opacity-95 transition-all">
          Sign In
        </button>
      </div>
      <p className="text-sm text-on-surface-variant text-center">
        Don&apos;t have an account?{" "}
        <Link href="/register" className="text-primary font-semibold">
          Create one
        </Link>
      </p>
    </div>
  );
}
