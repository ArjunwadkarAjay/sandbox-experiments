//! Lesson 09 — Threads, message passing, and shared state.
//!
//! Run: cargo run --bin concurrency

use std::sync::{Arc, Mutex, mpsc};
use std::thread;
use std::time::Duration;

fn main() {
    // ---------- Spawning threads ----------
    // `move` closure takes ownership of captured data.
    let greeting = String::from("hello from a thread");
    let handle = thread::spawn(|| { // EXPERIMENT: dropped `move` — closure borrows greeting
        println!("spawned: {greeting}");
    });

    // Join waits for the thread to finish — otherwise main may exit first.
    handle.join().expect("thread panicked");

    // ---------- Message passing: channels (mpsc = multiple producer, single consumer) ----------
    let (tx, rx) = mpsc::channel();

    for id in 1..=3 {
        let tx = tx.clone(); // each producer gets its own sender
        thread::spawn(move || {
            let msg = format!("message from worker {id}");
            thread::sleep(Duration::from_millis(100 * id));
            tx.send(msg).expect("receiver dropped");
        });
    }
    drop(tx); // drop the original sender so the channel can close

    for received in rx {
        println!("worker said: {received}");
    }

    // ---------- Shared state: Arc<Mutex<T>> ----------
    // Arc = atomic reference count (share across threads),
    // Mutex = mutual exclusion (only one thread writes at a time).
    let counter = Arc::new(Mutex::new(0));
    let mut handles = Vec::new();

    for _ in 0..5 {
        let counter = Arc::clone(&counter);
        handles.push(thread::spawn(move || {
            let mut num = counter.lock().expect("mutex poisoned");
            *num += 1;
        })); // lock guard dropped here → mutex released
    }

    for h in handles {
        h.join().expect("thread panicked");
    }
    println!("final counter = {}", *counter.lock().unwrap());
}
