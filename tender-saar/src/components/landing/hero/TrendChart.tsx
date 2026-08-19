"use client";

import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  CartesianGrid,
  Tooltip,
} from "recharts";

const data = [
  { day: "Mon", value: 18 },
  { day: "Tue", value: 24 },
  { day: "Wed", value: 20 },
  { day: "Thu", value: 37 },
  { day: "Fri", value: 31 },
  { day: "Sat", value: 48 },
  { day: "Sun", value: 56 },
];

export default function TrendChart() {
  return (
    <div className="relative overflow-hidden rounded-3xl border border-white/10 bg-[#101C2C]/90 p-6">

      {/* Glow */}

      <div className="absolute right-0 top-0 h-52 w-52 rounded-full bg-[#D9A94E]/10 blur-3xl" />

      <div className="relative">

        {/* Heading */}

        <div className="mb-6 flex items-center justify-between">

          <div>

            <h3 className="text-lg font-semibold text-white">
              AI Tender Trend
            </h3>

            <p className="mt-1 text-sm text-slate-400">
              Weekly matching performance
            </p>

          </div>

          <div className="rounded-full bg-[#35B8A6]/10 px-4 py-2 font-mono text-xs font-semibold text-[#35B8A6]">
            LIVE
          </div>

        </div>

        {/* Chart */}

        <div className="h-64 w-full">

          <ResponsiveContainer width="100%" height="100%">

            <AreaChart data={data}>

              <defs>

                <linearGradient
                  id="trendFill"
                  x1="0"
                  y1="0"
                  x2="0"
                  y2="1"
                >

                  <stop
                    offset="0%"
                    stopColor="#D9A94E"
                    stopOpacity={0.6}
                  />

                  <stop
                    offset="100%"
                    stopColor="#D9A94E"
                    stopOpacity={0}
                  />

                </linearGradient>

              </defs>

              <CartesianGrid
                stroke="#23354E"
                strokeDasharray="4 4"
              />

              <XAxis
                dataKey="day"
                tick={{
                  fill: "#94A3B8",
                  fontSize: 12,
                }}
                axisLine={false}
                tickLine={false}
              />

              <Tooltip
                cursor={{
                  stroke: "#D9A94E",
                  strokeWidth: 1,
                }}
                contentStyle={{
                  background: "#16283F",
                  border: "1px solid rgba(255,255,255,.08)",
                  borderRadius: "16px",
                  color: "#fff",
                }}
              />

              <Area
                type="monotone"
                dataKey="value"
                stroke="#D9A94E"
                strokeWidth={4}
                fill="url(#trendFill)"
                activeDot={{
                  r: 6,
                  fill: "#D9A94E",
                }}
              />

            </AreaChart>

          </ResponsiveContainer>

        </div>

      </div>

    </div>
  );
}
