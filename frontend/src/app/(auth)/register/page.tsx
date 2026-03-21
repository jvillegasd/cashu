import Link from "next/link";

export default function RegisterPage() {
  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-3xl font-extrabold tracking-tighter text-on-surface">
          Create account
        </h1>
        <p className="text-on-surface-variant mt-1">
          Start tracking your finances with Cashu
        </p>
      </div>
      <div className="bg-surface-container-lowest shadow-ambient rounded-xl p-8 space-y-6">
        <div className="space-y-2">
          <label className="block text-[10px] font-bold text-on-surface-variant uppercase tracking-widest">
            Full Name
          </label>
          <input
            type="text"
            placeholder="John Doe"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
          />
        </div>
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
            placeholder="Min 8 characters"
            className="w-full bg-surface-container-low border border-outline-variant/20 rounded py-3 px-4 text-on-surface focus:ring-2 focus:ring-primary transition-all outline-none"
          />
        </div>
        <button className="w-full bg-primary text-on-primary py-3 rounded font-bold text-sm hover:opacity-95 transition-all">
          Create Account
        </button>
      </div>
      <p className="text-sm text-on-surface-variant text-center">
        Already have an account?{" "}
        <Link href="/login" className="text-primary font-semibold">
          Sign in
        </Link>
      </p>
    </div>
  );
}
