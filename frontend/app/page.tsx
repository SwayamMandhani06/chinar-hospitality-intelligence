import Link from "next/link";
import { Connectivity } from "./connectivity";

export default function Home() {
  return (
    <>
      <a className="skip" href="#main">Skip to content</a>
      <header className="border-b border-stone-200">
        <div className="frame flex items-center justify-between gap-3">
          <div className="brand flex items-center gap-3">
            <svg aria-hidden="true" viewBox="0 0 36 40" width="32" height="36">
              <path fill="#ae532b" d="M18 0l5 12 6-4-2 10 9-2-7 10 2 3-12 1v9h-2v-9L5 29l2-3-7-10 9 2L7 8l6 4Z"/>
              <path stroke="#fffaf2" fill="none" d="M18 30V12m0 14L9 20m9 6 9-6"/>
            </svg>
            Chinar Intelligence
          </div>
          <nav aria-label="Main"><Link href="/" aria-current="page">System status</Link></nav>
        </div>
      </header>
      <main className="frame" id="main">
        <p className="eyebrow">Service connections</p>
        <h1>System status</h1>
        <p className="intro">Check whether the application can reach the API and its database.</p>
        <Connectivity />
        <section aria-labelledby="data-title" className="note">
          <h2 id="data-title">Business data</h2>
          <p>Datasets and analytics have not been initialized. These checks only test connectivity.</p>
        </section>
      </main>
    </>
  );
}
