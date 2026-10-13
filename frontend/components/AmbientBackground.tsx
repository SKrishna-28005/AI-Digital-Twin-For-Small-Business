"use client";

import { useEffect, useRef } from "react";

export default function AmbientBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d", { alpha: false });
    if (!ctx) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const coarsePointer = window.matchMedia("(pointer: coarse)");

    interface Particle {
      x: number;
      y: number;
      vx: number;
      vy: number;
      phase: number;
    }

    const CONFIG = {
      particleDensity: 0.000035,
      minParticles: 22,
      maxParticles: 55,
      particleSpeed: 0.50,
      linkDistance: 125,
      linkOpacity: 0.25,
      particleOpacity: 0.78,
      particleRadius: 1.2,
      cursorRadius: 240,
      cursorGlowOpacity: 0.75,
      cursorInfluence: 0.055,
      cursorEase: 0.045,
      ambientOpacity: 0.055,
      maxDpr: 1.5,
      fps: 30
    };

    let width = 0;
    let height = 0;
    let dpr = 1;
    let particles: Particle[] = [];
    let animationId = 0;
    let lastFrame = 0;
    let running = false;

    const pointer = {
      x: -1000,
      y: -1000,
      targetX: -1000,
      targetY: -1000,
      active: false
    };

    const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

    function createParticle(): Particle {
      return {
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * CONFIG.particleSpeed,
        vy: (Math.random() - 0.5) * CONFIG.particleSpeed,
        phase: Math.random() * Math.PI * 2
      };
    }

    function initializeParticles() {
      const count = Math.max(
        CONFIG.minParticles,
        Math.min(
          CONFIG.maxParticles,
          Math.round(width * height * CONFIG.particleDensity)
        )
      );

      particles = Array.from({ length: count }, createParticle);
    }

    function drawBase() {
      if (!ctx) return;
      ctx.fillStyle = "#090a0c";
      ctx.fillRect(0, 0, width, height);

      const ambient = ctx.createRadialGradient(
        width * 0.53, height * 0.45, 0,
        width * 0.53, height * 0.45,
        Math.max(width, height) * 0.72
      );

      ambient.addColorStop(0, "rgba(27,43,78,0.10)");
      ambient.addColorStop(0.55, "rgba(15,24,43,0.035)");
      ambient.addColorStop(1, "rgba(9,10,12,0)");

      ctx.fillStyle = ambient;
      ctx.fillRect(0, 0, width, height);
    }

    function drawCursorGlow() {
      if (!ctx || !pointer.active || coarsePointer.matches || reducedMotion.matches) return;

      const glow = ctx.createRadialGradient(
        pointer.x, pointer.y, 0,
        pointer.x, pointer.y,
        CONFIG.cursorRadius
      );

      glow.addColorStop(0, `rgba(63,99,177,${CONFIG.cursorGlowOpacity})`);
      glow.addColorStop(0.45, "rgba(39,62,111,0.025)");
      glow.addColorStop(1, "rgba(9,10,12,0)");

      ctx.fillStyle = glow;
      ctx.fillRect(0, 0, width, height);
    }

    function updateParticles() {
      for (const p of particles) {
        p.phase += 0.004;

        p.x += p.vx + Math.sin(p.phase) * 0.018;
        p.y += p.vy + Math.cos(p.phase) * 0.018;

        if (p.x < -10) p.x = width + 10;
        if (p.x > width + 10) p.x = -10;
        if (p.y < -10) p.y = height + 10;
        if (p.y > height + 10) p.y = -10;

        if (pointer.active && !coarsePointer.matches && !reducedMotion.matches) {
          const dx = p.x - pointer.x;
          const dy = p.y - pointer.y;
          const distance = Math.hypot(dx, dy);

          if (distance < CONFIG.cursorRadius && distance > 1) {
            const strength = (1 - distance / CONFIG.cursorRadius) * CONFIG.cursorInfluence;
            p.x += (dx / distance) * strength;
            p.y += (dy / distance) * strength;
          }
        }
      }
    }

    function drawParticles() {
      if (!ctx) return;
      const maxDistanceSquared = CONFIG.linkDistance * CONFIG.linkDistance;

      for (let i = 0; i < particles.length; i++) {
        const a = particles[i];

        ctx.beginPath();
        ctx.arc(a.x, a.y, CONFIG.particleRadius, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(120,155,255,${CONFIG.particleOpacity})`;
        ctx.fill();

        for (let j = i + 1; j < particles.length; j++) {
          const b = particles[j];
          const dx = a.x - b.x;
          const dy = a.y - b.y;
          const distanceSquared = dx * dx + dy * dy;

          if (distanceSquared < maxDistanceSquared) {
            const distance = Math.sqrt(distanceSquared);
            const fade = 1 - distance / CONFIG.linkDistance;

            ctx.beginPath();
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);

            ctx.strokeStyle = `rgba(101,132,197,${CONFIG.linkOpacity * fade})`;
            ctx.lineWidth = 0.7;
            ctx.stroke();
          }
        }
      }
    }

    function drawStatic() {
      drawBase();
      drawParticles();
    }

    function resize() {
      if (!canvas) return;
      width = window.innerWidth;
      height = window.innerHeight;

      dpr = Math.min(window.devicePixelRatio || 1, CONFIG.maxDpr);

      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);

      if (ctx) {
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      }

      initializeParticles();
      drawStatic();
    }

    function render(timestamp: number) {
      if (!running) return;

      animationId = requestAnimationFrame(render);

      const frameInterval = 1000 / CONFIG.fps;

      if (timestamp - lastFrame < frameInterval) return;
      lastFrame = timestamp;

      pointer.x = lerp(pointer.x, pointer.targetX, CONFIG.cursorEase);
      pointer.y = lerp(pointer.y, pointer.targetY, CONFIG.cursorEase);

      drawBase();

      if (!reducedMotion.matches) {
        updateParticles();
      }

      drawCursorGlow();
      drawParticles();
    }

    function start() {
      if (running) return;
      running = true;
      lastFrame = 0;
      animationId = requestAnimationFrame(render);
    }

    function stop() {
      running = false;
      cancelAnimationFrame(animationId);
      drawStatic();
    }

    const onPointerMove = (event: PointerEvent) => {
      if (event.pointerType === "touch") return;
      pointer.targetX = event.clientX;
      pointer.targetY = event.clientY;
      pointer.active = true;
    };

    const onPointerOut = (event: PointerEvent) => {
      if (!event.relatedTarget) {
        pointer.active = false;
        pointer.targetX = -1000;
        pointer.targetY = -1000;
      }
    };

    const onVisibilityChange = () => {
      if (document.hidden) {
        stop();
      } else {
        start();
      }
    };

    const onReducedMotionChange = () => {
      if (reducedMotion.matches) {
        pointer.active = false;
      }
      drawStatic();
    };

    window.addEventListener("pointermove", onPointerMove, { passive: true });
    window.addEventListener("pointerout", onPointerOut);
    document.addEventListener("visibilitychange", onVisibilityChange);
    reducedMotion.addEventListener("change", onReducedMotionChange);

    let resizeTimer: ReturnType<typeof setTimeout>;
    const onResize = () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => {
        resize();
      }, 120);
    };
    window.addEventListener("resize", onResize, { passive: true });

    resize();

    if (reducedMotion.matches) {
      drawStatic();
    } else {
      start();
    }

    return () => {
      stop();
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerout", onPointerOut);
      document.removeEventListener("visibilitychange", onVisibilityChange);
      reducedMotion.removeEventListener("change", onReducedMotionChange);
      window.removeEventListener("resize", onResize);
      clearTimeout(resizeTimer);
    };
  }, []);

  return <canvas id="bg-animation" ref={canvasRef} aria-hidden="true" className="fixed inset-0 w-full h-full -z-10 pointer-events-none" />;
}
