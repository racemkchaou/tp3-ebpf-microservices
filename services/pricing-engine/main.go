package main

import (
	"crypto/sha256"
	"encoding/json"
	"log"
	"math/rand"
	"net/http"
	"os"
	"strconv"
	"syscall"
	"time"
)

var (
	baseLatencyMs = envFloat("BASE_LATENCY_MS", 15)
	slowProb      = envFloat("SLOW_PROBABILITY", 0)
	slowLatencyMs = envFloat("SLOW_LATENCY_MS", 600)
	errorRate     = envFloat("ERROR_RATE", 0)
	cpuBurnMs     = envFloat("CPU_BURN_MS", 0)

	unitsPerMs float64
	sink       byte
)

func envFloat(key string, def float64) float64 {
	if v := os.Getenv(key); v != "" {
		if f, err := strconv.ParseFloat(v, 64); err == nil {
			return f
		}
	}
	return def
}

// Temps CPU consomme par le processus (et non temps d'horloge) :
// la calibration reste correcte meme si le conteneur est limite en CPU.
func cpuTime() time.Duration {
	var ru syscall.Rusage
	syscall.Getrusage(syscall.RUSAGE_SELF, &ru)
	return time.Duration(ru.Utime.Nano() + ru.Stime.Nano())
}

func work(n int) {
	buf := make([]byte, 64)
	for i := 0; i < n; i++ {
		s := sha256.Sum256(buf)
		copy(buf, s[:])
	}
	sink = buf[0]
}

// Mesure combien d'iterations de "work" correspondent a 1 ms de CPU.
func calibrate() {
	n := 1000
	for {
		start := cpuTime()
		work(n)
		elapsed := cpuTime() - start
		if elapsed > 50*time.Millisecond {
			unitsPerMs = float64(n) / (float64(elapsed) / float64(time.Millisecond))
			return
		}
		n *= 2
	}
}

func burn(ms float64) {
	work(int(ms * unitsPerMs))
}

func price(w http.ResponseWriter, r *http.Request) {
	// 1. Injection d'erreurs HTTP 500
	if rand.Float64() < errorRate {
		http.Error(w, `{"error":"erreur simulee"}`, http.StatusInternalServerError)
		return
	}
	// 2. Injection de charge CPU
	if cpuBurnMs > 0 {
		burn(cpuBurnMs)
	}
	// 3. Latence normale ou latence de traine
	d := baseLatencyMs
	if rand.Float64() < slowProb {
		d = slowLatencyMs
	}
	time.Sleep(time.Duration(d * float64(time.Millisecond)))

	item := r.URL.Query().Get("item")
	sum := 0
	for _, c := range item {
		sum += int(c)
	}
	w.Header().Set("Content-Type", "application/json")
	json.NewEncoder(w).Encode(map[string]any{
		"item":  item,
		"price": float64(10 + sum%90),
	})
}

func main() {
	calibrate()
	log.Printf("pricing-engine : latence=%.0fms lent=%.2f@%.0fms erreurs=%.2f cpu=%.1fms (%.0f iter/ms)",
		baseLatencyMs, slowProb, slowLatencyMs, errorRate, cpuBurnMs, unitsPerMs)
	http.HandleFunc("/price", price)
	log.Fatal(http.ListenAndServe(":8080", nil))
}