// Command webhook receives Sparkle's events, checks their signature and prints each one once.
package main

import (
	"fmt"
	"log"
	"net/http"
	"os"
	"sync"

	"github.com/sparklecomputer/sparkle-go/sparkle"
)

type receiver struct {
	secret string
	// Event ids, in memory until a restart. In production, insert the id under a unique key in the
	// transaction that handles the event.
	handled sync.Map
}

func (rc *receiver) ServeHTTP(w http.ResponseWriter, r *http.Request) {
	event, err := sparkle.VerifyWebhook(r, rc.secret)
	if err != nil {
		http.Error(w, "invalid webhook", http.StatusBadRequest)
		return
	}
	if _, repeat := rc.handled.LoadOrStore(event.ID, nil); !repeat {
		if moment, ok := event.Data.(*sparkle.Moment); ok {
			fmt.Println(event.Type, moment.Kind, moment.Text)
		} else {
			fmt.Println(event.Type)
		}
	}
	w.WriteHeader(http.StatusNoContent)
}

func main() {
	secret := os.Getenv("SPARKLE_WEBHOOK_SECRET")
	if secret == "" {
		log.Fatal("SPARKLE_WEBHOOK_SECRET is not set")
	}
	http.Handle("POST /sparkle", &receiver{secret: secret})
	log.Println("listening on http://localhost:3000/sparkle")
	log.Fatal(http.ListenAndServe("localhost:3000", nil))
}
