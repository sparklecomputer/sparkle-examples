// Command live plays a short fictional call into Sparkle in real time and prints its moments as they
// are detected.
package main

import (
	"context"
	"fmt"
	"log"
	"os"
	"os/signal"
	"time"

	"github.com/sparklecomputer/sparkle-go/sparkle"
)

var call = []sparkle.TurnInput{
	{
		ID: "t1", Final: true, Speaker: "noor", Name: "Noor", Channel: sparkle.ChannelMic, Start: 0.5, End: 2.5,
		Text: "Thanks for joining. I'd like to settle the renewal today.",
	},
	{
		ID: "t2", Final: true, Speaker: "theo", Name: "Theo", Channel: sparkle.ChannelRemote, Start: 3, End: 6,
		Text: "I think our contract caps us at forty seats, but I'm not sure.",
	},
	{
		ID: "t3", Final: true, Speaker: "noor", Name: "Noor", Channel: sparkle.ChannelMic, Start: 10, End: 12,
		Text: "Okay, let's go with the annual plan at fifty seats.",
	},
	{
		ID: "t4", Final: true, Speaker: "theo", Name: "Theo", Channel: sparkle.ChannelRemote, Start: 25, End: 28,
		Text: "I'll send you the signed order form this afternoon.",
	},
}

func main() {
	log.SetFlags(0)
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
	defer stop()
	if err := run(ctx); err != nil {
		log.Fatal(err)
	}
}

func run(ctx context.Context) error {
	client, err := sparkle.New()
	if err != nil {
		return err
	}
	created, err := client.Conversations.Create(ctx, sparkle.CreateConversationParams{Title: "Renewal call"})
	if err != nil {
		return fmt.Errorf("create conversation: %w", err)
	}
	id := created.Conversation.ID
	fmt.Println("conversation", id)

	ctx, cancel := context.WithCancelCause(ctx)
	defer cancel(nil)
	go func() {
		if err := play(ctx, client, id); err != nil {
			cancel(err)
		}
	}()

	// The loop ends after conversation.ended, and reconnects by itself if the connection drops.
	for event, err := range client.Conversations.Stream(ctx, id, nil) {
		if ctx.Err() != nil {
			return context.Cause(ctx)
		}
		if err != nil {
			return err
		}
		switch data := event.Data.(type) {
		case *sparkle.Moment:
			fmt.Printf("%-14s %s: %s\n", data.Kind, data.Speaker, data.Text)
		case *sparkle.ConversationEnded:
			fmt.Printf("ended with %d moments\n", data.Summary.MomentsCount)
		}
	}
	return nil
}

// play sends each turn when its speaker would have finished it, then ends the conversation.
func play(ctx context.Context, client *sparkle.Client, id string) error {
	started := time.Now()
	for _, turn := range call {
		end := started.Add(time.Duration(turn.End * float64(time.Second)))
		select {
		case <-time.After(time.Until(end)):
		case <-ctx.Done():
			return ctx.Err()
		}
		if err := client.Conversations.Turns.Send(ctx, id, []sparkle.TurnInput{turn}); err != nil {
			return fmt.Errorf("send turn %s: %w", turn.ID, err)
		}
	}
	if _, err := client.Conversations.End(ctx, id); err != nil {
		return fmt.Errorf("end conversation: %w", err)
	}
	return nil
}
