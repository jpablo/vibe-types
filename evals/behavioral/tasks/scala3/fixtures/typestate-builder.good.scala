// The state stores the URL. Only RequestBuilder[HasUrl] has a build method.
// `RequestBuilder().build()` is a compile error.
case object NoUrl
final case class HasUrl(value: String)

final case class Request(url: String, method: Option[String])

final class RequestBuilder[S] private (
    private val state: S,
    private val methodOpt: Option[String],
) {
  def url(url: String): RequestBuilder[HasUrl] =
    new RequestBuilder(HasUrl(url), methodOpt)
  def method(method: String): RequestBuilder[S] =
    new RequestBuilder(state, Some(method))
}

object RequestBuilder {
  def apply(): RequestBuilder[NoUrl.type] = new RequestBuilder(NoUrl, None)
  extension (b: RequestBuilder[HasUrl])
    def build(): Request = Request(b.state.value, b.methodOpt)
}
