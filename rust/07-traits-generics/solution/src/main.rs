use std::f64::consts::PI;

trait Shape {
    fn area(&self) -> f64;
    fn name(&self) -> &'static str {
        "shape"
    }
}

struct Circle {
    radius: f64,
}

struct Rectangle {
    width: f64,
    height: f64,
}

struct Square {
    side: f64,
}

impl Shape for Circle {
    fn area(&self) -> f64 {
        PI * self.radius * self.radius
    }
    fn name(&self) -> &'static str {
        "circle"
    }
}

impl Shape for Rectangle {
    fn area(&self) -> f64 {
        self.width * self.height
    }
    fn name(&self) -> &'static str {
        "rectangle"
    }
}

impl Shape for Square {
    fn area(&self) -> f64 {
        self.side * self.side
    }
    fn name(&self) -> &'static str {
        "square"
    }
}

fn render_generic<T: Shape>(s: &T) {
    println!("[generic] {} -> area {:.2}", s.name(), s.area());
}

fn render_dyn(s: &dyn Shape) {
    println!("[dyn]     {} -> area {:.2}", s.name(), s.area());
}

impl From<f64> for Circle {
    fn from(radius: f64) -> Circle {
        Circle { radius }
    }
}

fn main() {
    let c = Circle { radius: 2.0 };
    let r = Rectangle {
        width: 3.0,
        height: 4.0,
    };
    let s = Square { side: 5.0 };

    render_generic(&c);
    render_generic(&r);
    render_generic(&s);

    render_dyn(&c);
    render_dyn(&r);

    let shapes: Vec<Box<dyn Shape>> = vec![
        Box::new(Circle { radius: 1.0 }),
        Box::new(Rectangle {
            width: 2.0,
            height: 3.0,
        }),
        Box::new(Square { side: 4.0 }),
        Box::new(Circle::from(9.0)),
    ];
    for shape in shapes.iter() {
        render_dyn(&**shape);
    }
}
