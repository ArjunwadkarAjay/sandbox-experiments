//! Lesson 04 — Structs, enums, and pattern matching.
//!
//! Run: cargo run --bin structs_enums

// A struct: named fields grouping related data.
#[derive(Debug)]
struct Player {
    name: String,
    score: u32,
}

// `impl` blocks attach methods to types. `&self` = borrow, `&mut self` = mutate.
impl Player {
    fn new(name: &str) -> Self {
        Player {
            name: name.to_string(),
            score: 0,
        }
    }

    fn add_points(&mut self, points: u32) {
        self.score += points;
    }

    // Associated function (no self) — used like `Player::new(...)`.
    fn champion(players: &[Player]) -> &Player {
        players.iter().max_by_key(|p| p.score).unwrap()
    }
}

// An enum: a value that is ONE OF several variants. Each variant can hold data.
#[derive(Debug)]
enum Message {
    Quit,
    Move { x: i32, y: i32 },
    Write(String),
}

// Pattern matching (`match`) deconstructs enums exhaustively — the compiler
// forces you to handle every variant.
fn handle(msg: Message) {
    match msg {
        Message::Quit => println!("quit requested"),
        Message::Move { x, y } => println!("moving to ({x}, {y})"),
        Message::Write(text) => println!("message: {text}"),
    }
}

fn main() {
    // Struct literal vs constructor
    let alice = Player::new("Alice"); // EXPERIMENT: dropped `mut` but add_points takes &mut self
    alice.add_points(50);
    alice.add_points(25);
    println!("player = {alice:?}"); // Debug formatting via derive

    let bob = Player {
        name: String::from("Bob"),
        ..Player::new("Bob") // struct update syntax (fills remaining fields)
    };
    println!("player = {bob:?}");

    let players = vec![alice, bob];
    println!(
        "roster: {} and {}",
        players[0].name, players[1].name
    );
    println!("champion = {:?}", Player::champion(&players));

    // Enum variants, matched one by one
    handle(Message::Quit);
    handle(Message::Move { x: 3, y: 7 });
    handle(Message::Write(String::from("hello enum")));

    // `if let` for matching a single case without a full `match`
    if let Message::Write(text) = Message::Write(String::from("only this")) {
        println!("if let caught: {text}");
    }
}
