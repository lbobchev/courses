// TODO: Define a Pixel struct with fields r, g, b (all u8).
//       Derive Debug and Clone so it can be printed and duplicated.

// TODO: Implement Pixel::new(r, g, b) -> Pixel and a method
//       `invert` that returns a new Pixel with each channel subtracted from 255.
//       (self is consumed by value here — that's fine, we return a new one.)

// TODO: Implement invert_image(image: Vec<Pixel>) -> Vec<Pixel>.
//       It takes OWNERSHIP of the buffer (a move). Use `.into_iter().map(...)`.
//       After this call, the caller's original Vec is no longer usable.

// TODO (extra): Define Point { x: i32, y: i32 } deriving Copy, Clone, Debug.
//       Write a function `shift(p: Point) -> Point` that adds 1 to each coord.
//       Because Point is Copy, the caller's original stays usable.

fn main() {
    // TODO: Build a Vec<Pixel> named `image` with a couple of Pixels.

    // TODO: Call invert_image(image) and print the result with {:?}.
    //       Notice `image` is moved afterwards.

    // TODO: Call invert_image again on a CLONE so you keep the original:
    //       let original = vec![Pixel::new(0, 0, 0)];
    //       let inverted2 = invert_image(original.clone());
    //       println!("kept: {:?}", original);

    println!("TODO: build and invert the pixel buffer");
}
