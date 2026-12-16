#[derive(Debug, Clone)]
struct Pixel {
    r: u8,
    g: u8,
    b: u8,
}

impl Pixel {
    fn new(r: u8, g: u8, b: u8) -> Self {
        Pixel { r, g, b }
    }

    fn invert(self) -> Self {
        Pixel {
            r: 255 - self.r,
            g: 255 - self.g,
            b: 255 - self.b,
        }
    }
}

fn invert_image(image: Vec<Pixel>) -> Vec<Pixel> {
    image.into_iter().map(Pixel::invert).collect()
}

#[derive(Debug, Copy, Clone)]
struct Point {
    x: i32,
    y: i32,
}

fn shift(p: Point) -> Point {
    Point {
        x: p.x + 1,
        y: p.y + 1,
    }
}

fn main() {
    let image = vec![Pixel::new(10, 20, 30), Pixel::new(200, 100, 50)];
    let inverted = invert_image(image);
    println!("inverted: {:?}", inverted);

    let original = vec![Pixel::new(0, 0, 0)];
    let inverted2 = invert_image(original.clone());
    println!("original kept (cloned): {:?}", original);
    println!("inverted2: {:?}", inverted2);

    let p = Point { x: 1, y: 2 };
    let q = shift(p);
    println!("p still usable (Copy): {:?}, q: {:?}", p, q);
}
