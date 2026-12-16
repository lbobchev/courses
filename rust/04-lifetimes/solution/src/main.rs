fn longest<'a>(a: &'a str, b: &'a str) -> &'a str {
    if a.len() >= b.len() { a } else { b }
}

fn parse_kv(line: &str) -> Option<(&str, &str)> {
    let eq = line.find('=')?;
    Some((&line[..eq], &line[eq + 1..]))
}

struct Config<'a> {
    name: &'a str,
    value: &'a str,
}

fn main() {
    let a = "short";
    let b = "longer string";
    println!("longest: {}", longest(a, b));

    let raw = String::from("host=example.com");
    let (k, v) = parse_kv(&raw).unwrap();
    let cfg = Config { name: k, value: v };
    println!("{} = {}", cfg.name, cfg.value);

    let forever: &'static str = "I am 'static";
    println!("{forever}");
}
