// comment
use std::collections::HashMap;

#[derive(Debug, Clone)]
pub struct Point<T> {
    x: T,
    y: T,
}

impl<T: Copy> Point<T> {
    pub fn new(x: T, y: T) -> Self {
        Self { x, y }
    }
}

enum Shape {
    Circle(f64),
    Square { side: f64 },
}

fn area<'a>(s: &'a Shape) -> f64 {
    match s {
        Shape::Circle(r) => std::f64::consts::PI * r * r,
        Shape::Square { side } => side * side,
    }
}

fn main() {
    let mut map: HashMap<String, i32> = HashMap::new();
    map.insert("one".to_string(), 1);
    println!("{:?} {}", map, 3.14);
    let p = Point::new(1, 2);
    if let Some(v) = map.get("one") { assert!(*v == 1); }
}
